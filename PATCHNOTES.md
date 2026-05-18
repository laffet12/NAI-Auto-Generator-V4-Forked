# NAI Auto Generator V4.5 패치 노트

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
