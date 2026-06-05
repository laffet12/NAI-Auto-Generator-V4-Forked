"""
gallery_metadata.py - 갤러리 이미지 메타데이터 데이터 클래스

ImageMetadata 및 CharacterPromptData 데이터 클래스를 정의합니다.
NovelAI PNG 파일에서 추출된 생성 파라미터를 구조화하고,
Main_App.set_data()와 호환되는 딕셔너리 변환 및 표시 문자열 포맷팅을 제공합니다.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CharacterPromptData:
    """캐릭터 프롬프트 데이터 (V4 캐릭터 프롬프트)"""
    prompt: str = ""
    negative_prompt: str = ""
    position: Optional[list] = None  # [x, y] where 0.0 <= x,y <= 1.0


@dataclass
class ImageMetadata:
    """NovelAI 이미지 생성 메타데이터

    PNG 파일에 내장된 생성 파라미터를 구조화한 데이터 클래스.
    prompt, width, height는 필수 필드이며, 나머지는 선택 필드로
    부재 시 기본값(빈 문자열, 0, 빈 배열)을 할당합니다.
    """

    # Required fields
    prompt: str = ""
    width: int = 1024
    height: int = 1024

    # Optional fields (with defaults)
    negative_prompt: str = ""
    steps: int = 0
    sampler: str = ""
    seed: int = 0
    scale: float = 0.0
    cfg_rescale: float = 0.0
    model: str = ""
    noise_schedule: str = ""

    # Character prompts (V4)
    character_prompts: list = field(default_factory=list)
    use_character_coords: bool = False

    def to_settings_dict(self) -> dict:
        """Main_App.set_data()와 호환되는 딕셔너리로 변환.

        set_data()는 텍스트 필드를 문자열로 받으며,
        sampler와 model은 별도 처리 로직이 있습니다.
        빈 문자열이나 0인 필드는 포함하지 않아 Main_App의 기존 값을 유지합니다.
        """
        result = {}

        # 항상 포함하는 필드 (필수)
        result["prompt"] = self.prompt
        result["width"] = str(self.width)
        result["height"] = str(self.height)

        # 선택 필드: 값이 존재하는 경우에만 포함
        if self.negative_prompt:
            result["negative_prompt"] = self.negative_prompt
        else:
            result["negative_prompt"] = ""

        if self.steps > 0:
            result["steps"] = str(self.steps)

        if self.sampler:
            result["sampler"] = self.sampler

        if self.seed != 0:
            result["seed"] = str(self.seed)

        if self.scale > 0.0:
            result["scale"] = str(self.scale)

        if self.cfg_rescale > 0.0:
            result["cfg_rescale"] = str(self.cfg_rescale)
        else:
            result["cfg_rescale"] = "0"

        if self.model:
            result["model"] = self.model

        return result

    def to_display_string(self) -> str:
        """Metadata_Panel에 표시하기 위한 포맷된 키-값 텍스트로 변환.

        모든 필드를 포함하며, 빈 값은 "없음"으로 표시합니다.
        캐릭터 프롬프트가 있으면 순번으로 구분된 별도 섹션으로 포맷팅합니다.

        Validates: Requirements 9.1, 9.3, 9.4
        """
        none_placeholder = "없음"

        lines = []
        lines.append(f"Prompt: {self.prompt if self.prompt else none_placeholder}")
        lines.append(f"Negative Prompt: {self.negative_prompt if self.negative_prompt else none_placeholder}")
        lines.append(f"Width: {self.width}")
        lines.append(f"Height: {self.height}")
        lines.append(f"Steps: {self.steps if self.steps > 0 else none_placeholder}")
        lines.append(f"Sampler: {self.sampler if self.sampler else none_placeholder}")
        lines.append(f"Seed: {self.seed if self.seed != 0 else none_placeholder}")
        lines.append(f"Scale: {self.scale if self.scale > 0.0 else none_placeholder}")
        lines.append(f"CFG Rescale: {self.cfg_rescale if self.cfg_rescale > 0.0 else none_placeholder}")
        lines.append(f"Model: {self.model if self.model else none_placeholder}")
        lines.append(f"Noise Schedule: {self.noise_schedule if self.noise_schedule else none_placeholder}")

        # Character prompts sections
        if self.character_prompts:
            lines.append("")
            lines.append("--- Character Prompts ---")
            for i, char in enumerate(self.character_prompts):
                lines.append(f"")
                lines.append(f"[Character {i + 1}]")
                lines.append(f"  Prompt: {char.prompt if char.prompt else none_placeholder}")
                lines.append(f"  Negative Prompt: {char.negative_prompt if char.negative_prompt else none_placeholder}")
                if char.position is not None and len(char.position) == 2:
                    lines.append(f"  Position: ({char.position[0]:.2f}, {char.position[1]:.2f})")
                else:
                    lines.append(f"  Position: {none_placeholder}")

        return "\n".join(lines)

    @classmethod
    def from_raw_dict(cls, raw: dict) -> 'ImageMetadata':
        """원시 파싱된 JSON 딕셔너리에서 ImageMetadata를 구성.

        naiinfo_getter에서 추출된 raw JSON dict를 구조화합니다.
        prompt, width, height는 필수 필드이며, 나머지는 선택 필드로
        부재 시 기본값을 할당합니다.

        NovelAI 메타데이터 키 매핑:
        - negative_prompt: "uc" 또는 "negative_prompt"
        - character prompts: "characterPrompts" 배열 또는 "v4_prompt"/"v4_negative_prompt" 구조

        Validates: Requirements 8.3, 8.6
        """
        # Required fields with fallback defaults
        prompt = str(raw.get("prompt", ""))
        width = int(raw.get("width", 1024))
        height = int(raw.get("height", 1024))

        # Optional fields — "uc" is NovelAI's key for negative prompt
        negative_prompt = str(raw.get("uc") or raw.get("negative_prompt", ""))
        steps = int(raw.get("steps", 0))
        sampler = str(raw.get("sampler", ""))
        seed = int(raw.get("seed", 0))
        scale = float(raw.get("scale", 0.0))
        cfg_rescale = float(raw.get("cfg_rescale", 0.0))
        model = str(raw.get("model", ""))
        noise_schedule = str(raw.get("noise_schedule", ""))

        # Character prompts extraction
        character_prompts = []
        use_character_coords = False

        # Method 1: "characterPrompts" array (simple format)
        raw_chars = raw.get("characterPrompts", [])
        if isinstance(raw_chars, list) and raw_chars:
            for char_raw in raw_chars:
                if isinstance(char_raw, dict):
                    char_prompt = str(char_raw.get("prompt", ""))
                    char_negative = str(char_raw.get("uc") or char_raw.get("negative_prompt", ""))
                    char_position = char_raw.get("center", char_raw.get("position", None))
                    # Validate position format
                    if char_position is not None:
                        if isinstance(char_position, (list, tuple)) and len(char_position) == 2:
                            try:
                                char_position = [float(char_position[0]), float(char_position[1])]
                            except (ValueError, TypeError):
                                char_position = None
                        else:
                            char_position = None
                    character_prompts.append(CharacterPromptData(
                        prompt=char_prompt,
                        negative_prompt=char_negative,
                        position=char_position,
                    ))
            use_character_coords = bool(raw.get("use_coords", raw.get("use_character_coords", False)))

        # Method 2: V4 model "v4_prompt" / "v4_negative_prompt" structure
        elif "v4_prompt" in raw:
            v4_prompt = raw.get("v4_prompt", {})
            v4_negative = raw.get("v4_negative_prompt", {})

            caption = v4_prompt.get("caption", {}) if isinstance(v4_prompt, dict) else {}
            neg_caption = v4_negative.get("caption", {}) if isinstance(v4_negative, dict) else {}

            char_captions = caption.get("char_captions", [])
            neg_char_captions = neg_caption.get("char_captions", [])

            use_character_coords = bool(v4_prompt.get("use_coords", False))

            for i, char_cap in enumerate(char_captions):
                if not isinstance(char_cap, dict):
                    continue
                char_prompt_text = str(char_cap.get("char_caption", ""))

                # Get negative prompt from corresponding v4_negative_prompt entry
                char_neg_text = ""
                if i < len(neg_char_captions) and isinstance(neg_char_captions[i], dict):
                    char_neg_text = str(neg_char_captions[i].get("char_caption", ""))

                # Get position from "centers" array
                char_position = None
                centers = char_cap.get("centers", [])
                if isinstance(centers, list) and centers:
                    center = centers[0]
                    if isinstance(center, dict):
                        try:
                            x = float(center.get("x", 0.5))
                            y = float(center.get("y", 0.5))
                            char_position = [x, y]
                        except (ValueError, TypeError):
                            char_position = None

                character_prompts.append(CharacterPromptData(
                    prompt=char_prompt_text,
                    negative_prompt=char_neg_text,
                    position=char_position,
                ))

        return cls(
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
