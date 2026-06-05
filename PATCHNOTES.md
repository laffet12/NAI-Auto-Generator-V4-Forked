# NAI Auto Generator V4.5 패치 노트

---

## V4.5_2.6.06.05 (2026-06-05)

### 🏷️ 이미지 분석기 (WD SwinV2 Tagger v3) 업그레이드

기존 WD v1.4 계열 태거를 WD SwinV2 Tagger v3 모델로 업그레이드하고, 이미지 분석기 UI를 전면 개선했습니다.

**모델 지원:**
- WD SwinV2 Tagger v3 (`wd-swinv2-tagger-v3`) 모델 추가 — 기존 v2 모델과 병행 사용 가능
- onnxruntime 버전을 1.17.0+ 으로 업그레이드 (v3 모델 opset 지원)
- 옵션 → 태그 탭에서 모델 선택 및 다운로드 UI 추가
- v3 모델용 전처리 파이프라인 구현 (RGBA 알파 합성, 정사각 패딩 → 리사이즈)
- CSV 태그 파서 리팩토링 — v2/v3 형식 자동 감지 (카테고리 "9" 기반)

**UI 개선 (이미지 분석기 다이얼로그):**
- 왼쪽: 이미지 미리보기 표시 (드래그앤드롭)
- 오른쪽: 분석 결과 텍스트 표시
- General Tags Threshold 슬라이더 (0~1, 기본 0.35)
- Character Tags Threshold 슬라이더 (0~1, 기본 0.85)
- 📋 클립보드에 복사 버튼
- 🔍 분석 실행 / 초기화 버튼
- 이미지 드롭 시 자동 분석, threshold 변경 후 재분석 가능

**기타 변경:**
- 메뉴 명칭 변경: "태그 확인기" → "이미지 분석기(Danbooru Tagger)"
- 다이얼로그 메시지 용어 통일 ("이미지 분석 중..." 등)
- 모델 미설치 시 설정 자동 초기화 및 안내 메시지 추가
- 이미지 분석기 메뉴 항목 재활성화

### 🧪 테스트

- `tests/test_danbooru_tagger.py` 추가 — 23개 테스트 (property-based + unit)
  - CSV 파서: v2/v3 형식, 비연속 카테고리, 짧은 행 스킵, 언더스코어 치환
  - 이미지 전처리: RGBA→RGB 변환, 정사각 패딩, 출력 shape/dtype/범위, v2 알고리즘 정합성
  - 추론 로직: threshold 필터링, 태그 정렬, 제외 목록, 괄호 이스케이프, 태그 결합
  - 다운로드: URL 경로 구성, 에러 핸들링 (부분 실패, 모델 로드 실패, 추론 에러)

---

## V4.5_2.6.05.19 (2026-05-19)

### 🖼️ 샘플 이미지 갤러리 확장 기능 추가

메인 앱과 독립된 별도 윈도우로 동작하는 샘플 이미지 갤러리 기능을 추가했습니다. (도구 메뉴 → 📷 갤러리 / `Ctrl+G`)

- **썸네일 격자 브라우저** — 폴더 내 PNG 이미지를 150×150 썸네일로 표시, 반응형 열 수 조정, 백그라운드 로딩
- **메타데이터 표시** — 이미지 클릭 시 프롬프트, 네거티브, 해상도, 샘플러, 스텝, 시드, 스케일, 모델 등 전체 설정을 패널에 표시
- **캐릭터 프롬프트 표시** — V4 모델의 캐릭터 프롬프트/네거티브/위치 정보를 구분된 섹션으로 표시
- **설정 적용 (Apply)** — 선택한 이미지의 메타데이터를 메인 앱에 일괄 적용 (프롬프트, 네거티브, 해상도, 샘플러, 모델, 캐릭터 프롬프트 + 위치 포함)
- **다중 선택** — Ctrl+클릭으로 여러 이미지 선택, 전체 선택/해제 버튼
- **배치 생성** — 선택한 이미지들의 설정으로 순차/랜덤 연속 생성, 진행 표시 및 중지 기능
- **폴더 기억** — 마지막 사용 폴더를 자동 저장/복원
- **윈도우 상태 저장** — 크기, 위치, 스플리터 비율을 QSettings에 저장

### 🐛 버그 수정

- **메타데이터 파싱: 네거티브 프롬프트** — NovelAI의 `"uc"` 키를 인식하여 네거티브 프롬프트가 정상적으로 추출되도록 수정
- **메타데이터 파싱: V4 캐릭터 프롬프트** — `v4_prompt`/`v4_negative_prompt` 구조에서 캐릭터 프롬프트, 네거티브, 위치(centers) 정보를 올바르게 추출
- **위치 정보 UI 활성화** — 캐릭터에 실제 위치 데이터가 있으면 Position 탭을 자동으로 활성화하여 사용자가 확인/편집 가능
- **도구 메뉴 다국어 미표시** — `menu.tools` 번역 키를 4개 언어 파일(ko, en, ja, zh)에 추가

### 🔧 기타 변경

- ~~단부루 태그 분석기(Danbooru Tagger) 메뉴 항목 임시 비활성화 (모델 관련 문제)~~ → V4.5_2.6.05.20에서 재활성화 및 업그레이드

### 🧪 테스트

- 갤러리 모듈 전체 169개 단위 테스트 추가 (메타데이터 파싱, 폴더 스캔, 썸네일 로딩, UI 패널, 윈도우, 배치 매니저, 통합)

---

## V4.5_2.6.05.19 (2026-05-19)

### 🐛 태그 자동완성 가중치 접두사 버그 수정

- **가중치 접두사 포함 시 자동완성 미동작 수정** (`completer.py`)
  - `1.5::stan`, `::stan`, `-2::stan` 등 가중치 접두사(`숫자::` 또는 `::`)가 붙은 입력에서 자동완성 팝업이 표시되지 않던 문제 해결
  - `strip_weight_prefix()` 유틸리티 함수 추가: 가중치 접두사 패턴 감지 및 분리
  - `setCompletionPrefix()`: 키워드 부분만으로 태그 매칭 수행, Qt 내부 필터링 정상화
  - `insertCompletion()`: 자동완성 선택 시 가중치 접두사 보존 (예: `1.5::` + `standing` → `1.5::standing`)
  - `keyPressEvent`: prefix 비교 대상을 `self.completer.prefix`로 변경하여 가중치 접두사 포함 상태에서도 올바르게 동작
  - 단일 콜론(`:`)은 기존과 동일하게 키워드의 일부로 처리 (예: `artist:name` 정상 작동 유지)

### 🧪 테스트

- `tests/test_property_weight_prefix_bug.py` — 가중치 접두사 버그 탐색 및 수정 검증 테스트 (Hypothesis PBT 포함)
- `tests/test_property_weight_prefix_preservation.py` — 기존 자동완성 동작 보존 검증 테스트

---

## V4.5_2.6.05.11b (2026-05-11)

### 🖥️ 좁은 창 버튼 텍스트 겹침 수정

Windows 절반 화면(예: Full HD 960px) 배치 시 하단 버튼 텍스트가 겹치거나 잘리던 문제를 수정했습니다.

- **반응형 버튼 텍스트** (`gui.py`, `gui_init.py`)
  - 우측 패널 너비가 500px 미만일 때 버튼 레이블을 자동으로 단축 표시
    - 예: `세팅별 연속 생성` → `세팅별`, `이미지 크기 초기화` → `초기화`
  - 우측 패널이 넓어지면 전체 레이블로 자동 복원
  - 기존 `adjust_for_small_screen()`의 한국어 `'('` 검사 버그 수정 — 한국어 버튼에 작동하지 않던 문제 해결
  - `button_save_image`, `button_reset_size` 를 `parent` 속성으로 저장하여 adjust 함수에서 접근 가능하도록 수정

- **다국어 단축 레이블** (`languages/ko.json`, `en.json`, `ja.json`, `zh.json`)
  - 4개 언어 파일에 `_short` 접미사 키 추가 (`generate.once_short`, `ui.reset_image_size_short` 등)
  - 언어 설정에 맞춰 단축 레이블이 표시됨

- **판단 기준 개선** (`gui.py`)
  - 전체 창 너비 대신 **우측 패널 실제 너비** (`splitter.sizes()[1]`) 기반으로 전환 여부 결정
  - 초기 레이아웃 전 `sizes()` = `[0, 0]` 반환 시 `width × 0.4` 폴백으로 처리
  - 메인 윈도우 최소 너비 800px 설정 추가

---

## V4.5_2.6.05.11 (2026-05-11)

### 🐛 코드 리뷰 버그 수정 (5건)

- **Character Reference 위젯 이중 생성 수정** (`gui_init.py`)
  - `init_main_widget()`에서 `create_character_reference_widget()`가 두 번 호출되어 고스트 위젯이 남던 문제 해결
  - F1 토글 시 단일 위젯이 일관되게 표시/숨김 전환됨

- **`i18n.language_changed` 시그널 이중 연결 수정** (`gui.py`)
  - `__init__`에서 동일한 시그널 연결 블록이 중복 실행되어 언어 변경 핸들러가 2회 호출되던 문제 해결
  - 언어 변경 시 `on_language_changed`가 정확히 1회만 호출됨

- **설정 불러오기 실패 시 `NameError` 크래시 수정** (`gui_settings_io.py`, `gui_generation.py`)
  - `_load_settings` 반환 타입을 `bool` → `tuple[bool, Optional[str]]`로 확장
  - 실패 경로에서 스코프에 없는 변수 `e` 참조로 앱이 크래시하던 문제 해결
  - 이제 실패 사유를 포함한 경고 다이얼로그가 정상 표시됨

- **고아 `toggle_debug_mode` 모듈 레벨 함수 제거** (`gui.py`)
  - 클래스 밖에 잘못 정의된 dead code 함수 삭제
  - 옵션 다이얼로그의 정상 `debug_mode` 체크박스 기능은 그대로 유지

- **와일드카드 파이프라인 인덱스 불일치 수정** (`gui_generation.py`)
  - 메인 프롬프트와 캐릭터 슬롯이 같은 `##loopcard##` 토큰을 공유할 때 서로 다른 값으로 해석되던 문제 해결
  - 생성 사이클 시작 시 스냅샷을 1회 캡처하고, 메인/캐릭터 모두 동일 스냅샷 기반으로 해석

### 🧪 테스트

- `tests/test_code_review_fixes/` — 37개 테스트 추가
  - 버그 조건 탐색 테스트 (Hypothesis PBT 포함)
  - 수정 검증 테스트 (Fix Checking)
  - 보존 검증 테스트 (Preservation)
  - Public API 시그니처 회귀 테스트
  - 로그 메시지 회귀 테스트

---

## V4.5_2.6.05.08 (2026-05-08)

### 🏗️ GUI 모듈화 리팩토링

- `gui.py`(4,600줄)를 7개 Mixin 모듈로 분리하여 유지보수성 대폭 향상
  - `gui_generation.py` — 이미지 생성 로직
  - `gui_enhance.py` — 이미지 향상
  - `gui_workers.py` — QThread 워커 클래스
  - `gui_network.py` — 네트워크 모니터링
  - `gui_settings_io.py` — 설정 저장/로드
  - `gui_image_handlers.py` — 이미지 핸들링
  - `gui_utils.py` — 유틸리티 함수

### 🔒 보안 강화

- `gui_credentials.py` 추가: OS Keyring을 통한 자격증명 안전 저장 (비밀번호, API 토큰)
- `logger.py`에 민감정보 마스킹 필터 추가: Bearer 토큰, pst- API 키, 비밀번호가 로그에 노출되지 않음

### ✅ 입력 검증 시스템

- `validation.py` 추가: 생성 파라미터(너비, 높이, 스텝, 시드, CFG 스케일) 범위 검증
- 생성 버튼 클릭 시 잘못된 값 사전 차단, 4개 언어 오류 메시지 지원

### ⏸️ 자동 생성 일시정지/재개

- 자동 생성 중 **일시정지** 버튼으로 생성 흐름을 일시 중단 가능
- **재개** 버튼으로 중단 지점부터 이어서 생성
- 상태바에 **프로그레스 바** 추가: 자동 생성 진행 상황 시각적 표시

### 🔧 API 클라이언트 리팩토링

- `nai_generator.py`의 `generate_image()` 메서드를 4개 헬퍼로 분리 (`_resolve_model`, `_prepare_infill_params`, `_log_preflight`, `_execute_api_request`)
- `threading.Lock` 기반 토큰 갱신으로 동시 호출 시 경합 방지
- 전체 API 메서드에 타입 힌트 추가

### 🏷️ 태그 자동완성 개선

- 쉼표/개행 기반 토큰 파싱으로 변경: 하이픈(`-`) 포함 태그가 분리되지 않는 문제 해결
- 예: `long-hair` 입력 시 `long`과 `hair`로 분리되지 않고 정확히 매칭

### 🐛 버그 수정

- `gui_generation.py`: 인페인팅 시 `numpy` import 누락으로 `NameError` 발생하던 문제 수정
- `gui_generation.py`: `BytesIO()` → `io.BytesIO()` 참조 오류 수정
- `i18n_manager.py`: bare `except:` → `except (IndexError, KeyError):` 예외 처리 개선
- `gui_init.py`: bare `except:` → `except Exception:` 수정

### 🧪 테스트 & CI

- `tests/test_input_validation.py` — 입력 검증 29개 테스트
- `tests/test_i18n_manager.py` — 번역 키 완전성 12개 테스트
- `tests/test_nai_generator.py` — API 클라이언트 20개 테스트
- `.github/workflows/test.yml` — GitHub Actions CI 워크플로우 추가
- `setup.cfg` — mypy/flake8 정적 분석 설정

### 📝 기타

- `wildcard_applier.py`: 모든 public 메서드에 타입 힌트 추가
- `character_prompts_ui.py`: 캐릭터 카드 리사이즈 높이 저장/복원
- `requirements.txt`: `keyring>=23.0.0` 의존성 추가
- `README.md` 문서 업데이트

---

## V4.5_2.6.04.28 (2026-04-28)

### 🔁 세팅별 연속 생성 버튼 UI 노출

- 기존에 내부적으로만 존재하던 **"세팅별 연속 생성"** 버튼을 이미지 버튼 툴바에 정식 노출
- 여러 설정 파일(`.txt`)을 선택하면 각 설정을 순차적으로 적용하며 배치 생성 수행
- 생성된 이미지는 **설정 파일명 기반 서브폴더**에 자동 저장
- 연속 생성 대화상자(생성 횟수·간격·오류 처리)를 그대로 활용
- 활용 예시: 캐릭터별 일괄 생성, 해상도 비교 생성 등

---

## V4.5_2.6.04.23 (2026-04-23)

### 🔍 Danbooru 태그 자동완성 개선

- 태그 목록을 **인기도(post_count) 내림차순**으로 정렬하여 자주 쓰이는 태그가 상위에 표시
- **공백 ↔ 언더스코어 호환 검색** 지원: `blue sky` 입력 시 `blue_sky` 태그도 검색됨
- 검색 방식 분리: **prefix 매칭**(최대 50개) + **contains 매칭**(최대 50개)으로 관련 결과를 더 넓게 제공
- 내부 구조 개선: `TagData` dataclass 도입으로 태그 데이터 관리 일원화

---

## V4.5_2.6.04.22 (2026-04-22)

### 👥 캐릭터 프롬프트 카드 UI 컴팩트화

- 캐릭터 카드 기본 높이 **160px → 135px**로 축소하여 더 많은 카드를 한 화면에 표시
- 카드 헤더 레이아웃 개선: 제목 레이블과 이동/삭제 버튼을 **탭 위젯 코너 영역**으로 통합
  - 별도의 헤더 레이아웃 제거로 수직 공간 절약
  - 버튼 크기 24×22px → 22×20px로 소형화
- 캐릭터 프롬프트 설명(info) 영역 제거

### 🌐 언어 파일 정비

- 4개 언어 파일(ko/en/ja/zh) 들여쓰기 통일 (탭 → 스페이스)
- `base_prompt` 번역 키 추가 (기존 `prompt` 키와 구분)
- 미사용 `warning` 키 제거

---

## V4.5_2.6.04.17 (2026-04-17)

### 👥 캐릭터 카드 Position 탭 자동 확장

- **Position 탭** 선택 시 5×5 위치 그리드 표시에 필요한 최소 높이(320px)로 카드를 자동 확장
- 탭 전환 시 이전에 설정한 높이로 자동 복원

---

## V4.5_2.6.04.16 (2026-04-16)

### 👥 캐릭터 카드 높이 드래그 조절

- 캐릭터 카드 하단에 **드래그 리사이즈 핸들** 추가
  - 핸들을 위아래로 드래그하여 입력창 높이를 자유롭게 조절
  - 최소 높이 120px 제한
  - 마우스 호버 시 세로 리사이즈 커서 표시

---

## V4.5_2.6.04.15 (2026-04-15)

### ⚙️ Options 대화상자 네비게이션 사이드바

- Options 대화상자를 **사이드바 + 페이지 스택** 구조로 재편
- 7개 카테고리로 분류:

  | 카테고리 | 내용 |
  |---------|------|
  | Folders | 결과/설정/와일드카드/모델 경로 |
  | Filename | 파일명 형식 설정 |
  | Generation | 생성 관련 옵션 |
  | Resolution | 해상도 설정 |
  | Interface | UI 관련 설정 |
  | Tags | 태그 자동완성 설정 |
  | Log | 로그 설정 |

- 기존 543줄 분량의 미사용 코드(`_old_placeholder()`) 제거

---

## V4.5_2.6.04.14 (2026-04-14)

### 🖥️ UI 대규모 개선

#### Options & Settings 통합 패널

- "Image Options"와 "Advanced Settings" 두 개의 독립 패널을 하나의 **"Options & Settings"** 그룹박스로 통합
- QGridLayout 기반의 4컬럼 효율적 배치로 좁은 화면에서도 정상 표시:
  - 1행: 모델 선택 (전체 너비)
  - 2행: 해상도 프리셋 선택
  - 3행: 너비(W) / 높이(H) / Random 체크박스
  - 4행: 샘플러 · 노이즈 스케줄
  - 5행: Steps · Prompt Guidance (CFG Scale)
  - 6행: Seed/Fix/Random · Prompt Guidance Rescale
  - 7행: Variety+ · Legacy Mode
- 기존의 수직 구분선 제거

#### 결과 프롬프트 오버레이

- 결과 프롬프트 표시 방식 변경: 별도 하단 패널 → **이미지 위 반투명 오버레이**
- 결과 이미지 하단 바에 **"프롬프트 결과 표시"** 체크박스 추가로 표시/숨김 토글
- `Files` → `Option` → 프롬프트 설정에서 **오버레이 텍스트 색상** 커스터마이징 가능

#### Generate 버튼 위치 변경

- "1회 생성", "연속 생성" 버튼이 좌측 패널에서 **결과 이미지 영역 하단 바**로 이동
- 하단 바 구성 (왼쪽 → 오른쪽):  
  `[1회 생성]` `[연속 생성]` `|` (여백) `[이미지 저장]` `[크기 초기화]` `[☐ 프롬프트 결과 표시]`
- "세팅별 연속 생성" 버튼은 하위 호환성 유지를 위해 내부적으로 존재하나 UI에서 숨김

### 🤖 지원 모델 확장

기존 3개에서 **5개**로 확장:

| 모델 ID | 표시 이름 | 비고 |
|---------|----------|------|
| `nai-diffusion-4-5-full` | NAI Diffusion 4.5 Full | 기본값 |
| `nai-diffusion-4-5-curated` | NAI Diffusion 4.5 Curated | |
| `nai-diffusion-4-full` | NAI Diffusion 4 Full | |
| `nai-diffusion-4-curated-preview` | NAI Diffusion 4 Curated | **신규** |
| `nai-diffusion-3` | NAI Diffusion 3 | **신규** |

- V3 모델 선택 시 V4 전용 파라미터(`v4_prompt`, `characterPrompts`, `v4_model_preset` 등) 자동 제외하여 API 호환성 보장


### 🔑 API 키 로그인 지원

- 로그인 대화상자에 **"API 키"** 탭 추가 (기존 ID/Password 탭과 병행)
- NovelAI Persistent API Token (`pst-...`)으로 직접 로그인 가능
- 토큰 취득 방법: NovelAI 설정 → Account → "Get Persistent API Token"
- 토큰 표시/숨김 토글 버튼 제공

### 📝 프롬프트 UI 개선

- Prompt / Negative Prompt 입력 영역을 **탭(Tab) UI**로 전환
- 각 탭 제목에 현재 문자 수 실시간 표시 (예: `Prompt (248)`)
- 긴 프롬프트 작성 시 가독성 향상

### 👥 캐릭터 프롬프트 레이아웃 변경

- 캐릭터 프롬프트 패널을 수평 배열에서 **수직 스크롤** 레이아웃으로 변경
- 6개 캐릭터 추가 시에도 UI 오버플로우 없이 스크롤로 접근 가능

### 🌐 네트워크 상태 팝업 제거

- 네트워크 연결/해제 시 팝업 알림 제거
- 상태바에 조용하게 업데이트되도록 변경 (방해 최소화)

### 🔧 코드 품질 개선

- JSON 언어 파일 중복 키 제거
- mutable 기본 인자 버그 수정
- 4개 언어 파일(ko/en/ja/zh) 전체 i18n 누락 항목 보완
- bare except 정리 → 명시적 예외 처리로 전환
- danbooru_tagger 입력 검증 로직 추가
- 로깅 통일: `logging.xxx()` → `logger.xxx()`
- 중복 캐릭터 프롬프트 재구성 코드를 공유 메서드로 추출

---

## V4.5_2.6.02.02 이전

이전 업데이트 내역은 [GitHub Releases](https://github.com/sagawa8b/NAI-Auto-Generator-V4/releases) 또는 Git 로그를 참조하세요.
