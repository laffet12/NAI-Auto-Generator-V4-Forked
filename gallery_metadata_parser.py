"""
gallery_metadata_parser.py - 갤러리 메타데이터 파서 모듈

PNG 파일에서 NovelAI 메타데이터를 추출하고, ImageMetadata 객체를 직렬화/역직렬화합니다.
tEXt/iTXt 청크 → 스테가노그래피 순으로 메타데이터 추출을 시도합니다.

Validates: Requirements 8.1, 8.2, 8.3, 8.5, 8.6, 8.7, 9.1, 9.2, 9.3, 9.4
"""

import json
import re
from typing import Optional

from PIL import Image

from gallery_metadata import ImageMetadata, CharacterPromptData
from stealth_pnginfo import read_info_from_image_stealth
from logger import get_logger

logger = get_logger()


def parse_image_metadata(file_path: str) -> Optional[ImageMetadata]:
    """PNG 파일에서 NovelAI 메타데이터를 추출하여 ImageMetadata로 반환.

    Req 8.1: tEXt/iTXt 청크에서 "Comment" 키의 값을 JSON으로 파싱
    Req 8.2: tEXt/iTXt 실패 시 스테가노그래피 방식으로 추출 시도
    Req 8.5: 메타데이터가 없으면 None 반환
    Req 8.7: JSON 파싱 실패 시 None 반환하고 로그 기록

    Args:
        file_path: PNG 파일 경로

    Returns:
        ImageMetadata 객체 또는 None (메타데이터 없음/파싱 실패)
    """
    try:
        img = Image.open(file_path)
        img.load()
    except Exception as e:
        logger.error(f"Error loading image from file {file_path}: {e}")
        return None

    # Step 1: tEXt/iTXt 청크에서 추출 시도 (Req 8.1)
    raw_dict = _extract_from_text_chunks(img)

    # Step 2: 실패 시 스테가노그래피 방식으로 추출 시도 (Req 8.2)
    if raw_dict is None:
        raw_dict = _extract_from_steganography(img)

    # 메타데이터를 찾지 못함 (Req 8.5)
    if raw_dict is None:
        return None

    # JSON 딕셔너리를 ImageMetadata로 구조화 (Req 8.3, 8.6)
    try:
        return ImageMetadata.from_raw_dict(raw_dict)
    except Exception as e:
        logger.error(f"Error constructing ImageMetadata from raw dict for {file_path}: {e}")
        return None


def _extract_from_text_chunks(img: Image.Image) -> Optional[dict]:
    """tEXt/iTXt 청크에서 Comment 키를 읽어 JSON 파싱.

    img.info는 PNG의 tEXt/iTXt 청크를 딕셔너리로 제공합니다.
    "Comment" 키에 NovelAI 메타데이터 JSON이 저장되어 있습니다.
    """
    if not img.info:
        return None

    comment_str = img.info.get("Comment")
    if not comment_str:
        # naiinfo_getter 방식: img.info 전체를 JSON으로 직렬화 후 "Comment" 키 확인
        try:
            info_json = json.dumps(img.info)
            info_dict = json.loads(info_json)
            comment_str = info_dict.get("Comment")
        except (TypeError, json.JSONDecodeError):
            return None

    if not comment_str:
        return None

    try:
        raw_dict = json.loads(comment_str)
        if isinstance(raw_dict, dict):
            return raw_dict
    except (json.JSONDecodeError, TypeError) as e:
        logger.error(f"Error parsing Comment JSON from tEXt/iTXt: {e}")

    return None


def _extract_from_steganography(img: Image.Image) -> Optional[dict]:
    """스테가노그래피 방식으로 이미지 픽셀에서 메타데이터 추출."""
    try:
        stealth_data = read_info_from_image_stealth(img)
    except Exception as e:
        logger.error(f"Error reading stealth pnginfo: {e}")
        return None

    if not stealth_data:
        return None

    # stealth_data가 JSON 문자열인 경우 직접 파싱
    try:
        parsed = json.loads(stealth_data)
        if isinstance(parsed, dict):
            # "Comment" 키가 있으면 그 안의 JSON을 파싱
            if "Comment" in parsed:
                comment_str = parsed["Comment"]
                raw_dict = json.loads(comment_str)
                if isinstance(raw_dict, dict):
                    return raw_dict
            # "Comment" 없으면 parsed 자체가 메타데이터일 수 있음
            if "prompt" in parsed or "width" in parsed:
                return parsed
    except (json.JSONDecodeError, TypeError):
        pass

    # stealth_data 자체가 Comment JSON인 경우 (직접 메타데이터)
    try:
        raw_dict = json.loads(stealth_data)
        if isinstance(raw_dict, dict) and ("prompt" in raw_dict or "width" in raw_dict):
            return raw_dict
    except (json.JSONDecodeError, TypeError) as e:
        logger.error(f"Error parsing steganographic metadata JSON: {e}")

    return None


def serialize_metadata(metadata: ImageMetadata) -> str:
    """ImageMetadata를 사람이 읽을 수 있는 포맷 문자열로 변환.

    Req 9.1: 레이블이 붙은 키-값 쌍 형태
    Req 9.2: 라운드 트립 지원 (serialize → deserialize = 원본)
    Req 9.3: 캐릭터 프롬프트를 순번으로 구분된 섹션으로 포맷
    Req 9.4: 빈 필드는 "없음" 표시, 생략하지 않음

    Args:
        metadata: ImageMetadata 객체

    Returns:
        포맷된 문자열
    """
    return metadata.to_display_string()


def deserialize_metadata(formatted_str: str) -> Optional[ImageMetadata]:
    """포맷된 메타데이터 문자열을 파싱하여 ImageMetadata로 복원.

    Req 9.2: serialize_metadata의 결과를 파싱하여 원본 데이터 복원
    문자열 필드는 정확히 일치, 숫자 필드는 소수점 이하 2자리까지 일치.

    Args:
        formatted_str: serialize_metadata()가 생성한 포맷 문자열

    Returns:
        ImageMetadata 객체 또는 None (파싱 실패)
    """
    if not formatted_str or not formatted_str.strip():
        return None

    none_placeholder = "없음"
    lines = formatted_str.split("\n")

    # Parse main fields
    prompt = ""
    negative_prompt = ""
    width = 1024
    height = 1024
    steps = 0
    sampler = ""
    seed = 0
    scale = 0.0
    cfg_rescale = 0.0
    model = ""
    noise_schedule = ""
    character_prompts = []

    # Track which section we're in
    in_character_section = False
    has_current_character = False
    current_char_prompt = ""
    current_char_negative = ""
    current_char_position = None

    i = 0
    while i < len(lines):
        line = lines[i]

        # Main field parsing
        if line.startswith("Prompt: ") and not in_character_section:
            value = line[len("Prompt: "):]
            prompt = "" if value == none_placeholder else value
        elif line.startswith("Negative Prompt: ") and not in_character_section:
            value = line[len("Negative Prompt: "):]
            negative_prompt = "" if value == none_placeholder else value
        elif line.startswith("Width: ") and not in_character_section:
            try:
                width = int(line[len("Width: "):])
            except ValueError:
                pass
        elif line.startswith("Height: ") and not in_character_section:
            try:
                height = int(line[len("Height: "):])
            except ValueError:
                pass
        elif line.startswith("Steps: ") and not in_character_section:
            value = line[len("Steps: "):]
            if value == none_placeholder:
                steps = 0
            else:
                try:
                    steps = int(value)
                except ValueError:
                    steps = 0
        elif line.startswith("Sampler: ") and not in_character_section:
            value = line[len("Sampler: "):]
            sampler = "" if value == none_placeholder else value
        elif line.startswith("Seed: ") and not in_character_section:
            value = line[len("Seed: "):]
            if value == none_placeholder:
                seed = 0
            else:
                try:
                    seed = int(value)
                except ValueError:
                    seed = 0
        elif line.startswith("Scale: ") and not in_character_section:
            value = line[len("Scale: "):]
            if value == none_placeholder:
                scale = 0.0
            else:
                try:
                    scale = float(value)
                except ValueError:
                    scale = 0.0
        elif line.startswith("CFG Rescale: ") and not in_character_section:
            value = line[len("CFG Rescale: "):]
            if value == none_placeholder:
                cfg_rescale = 0.0
            else:
                try:
                    cfg_rescale = float(value)
                except ValueError:
                    cfg_rescale = 0.0
        elif line.startswith("Model: ") and not in_character_section:
            value = line[len("Model: "):]
            model = "" if value == none_placeholder else value
        elif line.startswith("Noise Schedule: ") and not in_character_section:
            value = line[len("Noise Schedule: "):]
            noise_schedule = "" if value == none_placeholder else value
        elif line.startswith("--- Character Prompts ---"):
            in_character_section = True
        elif in_character_section and re.match(r"\[Character \d+\]", line):
            # Save previous character if any
            if has_current_character:
                character_prompts.append(CharacterPromptData(
                    prompt=current_char_prompt,
                    negative_prompt=current_char_negative,
                    position=current_char_position,
                ))
            # Reset for new character
            has_current_character = True
            current_char_prompt = ""
            current_char_negative = ""
            current_char_position = None
        elif in_character_section and line.startswith("  Prompt: "):
            value = line[len("  Prompt: "):]
            current_char_prompt = "" if value == none_placeholder else value
        elif in_character_section and line.startswith("  Negative Prompt: "):
            value = line[len("  Negative Prompt: "):]
            current_char_negative = "" if value == none_placeholder else value
        elif in_character_section and line.startswith("  Position: "):
            value = line[len("  Position: "):]
            if value == none_placeholder:
                current_char_position = None
            else:
                # Parse "(x, y)" format
                match = re.match(r"\(([^,]+),\s*([^)]+)\)", value)
                if match:
                    try:
                        x = float(match.group(1))
                        y = float(match.group(2))
                        current_char_position = [x, y]
                    except ValueError:
                        current_char_position = None

        i += 1

    # Save last character if in character section
    if in_character_section and has_current_character:
        character_prompts.append(CharacterPromptData(
            prompt=current_char_prompt,
            negative_prompt=current_char_negative,
            position=current_char_position,
        ))

    # Handle edge case: first [Character N] encountered but no data written yet
    # (when all fields are empty/none for a character that exists)
    # This is handled by checking if we started a character section at all

    # Infer use_character_coords from whether any character has a position
    use_character_coords = any(
        c.position is not None for c in character_prompts
    )

    return ImageMetadata(
        prompt=prompt,
        width=width,
        height=height,
        negative_prompt=negative_prompt,
        steps=steps,
        sampler=sampler,
        seed=seed,
        scale=scale,
        cfg_rescale=cfg_rescale,
        model=model,
        noise_schedule=noise_schedule,
        character_prompts=character_prompts,
        use_character_coords=use_character_coords,
    )
