"""
gallery_batch_manager.py - 배치 생성 관리자

여러 샘플 이미지의 설정을 순차/랜덤으로 Main_App에 적용하고
생성을 실행하는 배치 생성 오케스트레이터.

BatchManager는 직접 이미지를 생성하지 않고, Main_App의 생성 파이프라인을
활용합니다: 설정 적용 → 생성 트리거 → 완료 대기 → 다음 항목 처리.

Validates: Requirements 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.7, 7.8, 7.9
"""

import random

from PyQt5.QtCore import QObject, pyqtSignal

from gallery_metadata_parser import parse_image_metadata
from logger import get_logger

logger = get_logger()


class BatchManager(QObject):
    """배치 생성 오케스트레이터.

    선택된 이미지들의 메타데이터를 순차 또는 랜덤 순서로
    Main_App에 적용하고 생성을 트리거합니다.

    Signals:
        progress_updated(int, int): (current_index, total_count) 진행 상황
        batch_completed(int): 완료된 총 항목 수
        batch_item_failed(str, str): (file_path, error_message) 실패한 항목

    Args:
        main_window: NAIAutoGeneratorWindow 인스턴스
        parent: 부모 QObject (기본값 None)
    """

    progress_updated = pyqtSignal(int, int)   # (current_index, total_count)
    batch_completed = pyqtSignal(int)         # completed_count
    batch_item_failed = pyqtSignal(str, str)  # (file_path, error_message)

    # Minimum number of selected images to start batch (Req 7.7)
    MIN_BATCH_SIZE = 2

    def __init__(self, main_window=None, parent=None):
        super().__init__(parent)
        self._main_window = main_window

        # Batch state
        self._queue: list = []
        self._current_index: int = 0
        self._total_count: int = 0
        self._is_running: bool = False
        self._stop_requested: bool = False
        self._completed_count: int = 0

        # Connection to main_window's generation completion signal
        self._generation_connected: bool = False

    @property
    def is_running(self) -> bool:
        """배치 생성이 현재 진행 중인지 여부."""
        return self._is_running

    def start(self, file_paths: list, mode: str = 'sequential') -> None:
        """배치 생성을 시작합니다.

        Args:
            file_paths: 생성할 이미지 파일 경로 목록
            mode: 'sequential' (순차) 또는 'random' (랜덤)

        Raises:
            ValueError: file_paths가 MIN_BATCH_SIZE 미만인 경우
        """
        if len(file_paths) < self.MIN_BATCH_SIZE:
            raise ValueError(
                f"배치 생성에는 최소 {self.MIN_BATCH_SIZE}개 이미지가 필요합니다. "
                f"현재: {len(file_paths)}개"
            )

        if self._is_running:
            logger.warning("Batch generation already running, ignoring start request")
            return

        # Prepare queue based on mode (Req 7.2)
        self._queue = list(file_paths)
        if mode == 'random':
            random.shuffle(self._queue)

        # Initialize state
        self._current_index = 0
        self._total_count = len(self._queue)
        self._is_running = True
        self._stop_requested = False
        self._completed_count = 0

        logger.info(
            f"Batch generation started: {self._total_count} items, mode={mode}"
        )

        # Connect to main_window generation completion signal
        self._connect_generation_signal()

        # Emit initial progress (Req 7.3)
        self.progress_updated.emit(1, self._total_count)

        # Process first item
        self._process_current_item()

    def stop(self) -> None:
        """배치 생성을 현재 항목 완료 후 중지합니다 (Req 7.5).

        현재 진행 중인 생성이 완료된 후 배치를 중단합니다.
        즉시 중단이 아닌 graceful stop입니다.
        """
        if not self._is_running:
            return

        self._stop_requested = True
        logger.info(
            f"Batch generation stop requested. "
            f"Will stop after current item ({self._current_index + 1}/{self._total_count})"
        )

    def _connect_generation_signal(self) -> None:
        """Main_App의 생성 완료 시그널에 연결합니다.

        Main_App의 GenerateThread는 generate_result(int, str) 시그널을 통해
        생성 완료를 알립니다. BatchManager는 이 시그널을 수신하여 다음 항목을
        처리합니다.

        Each call to on_click_generate_once() creates a new GenerateThread,
        so we connect after each trigger via _connect_current_thread().
        """
        if self._generation_connected or self._main_window is None:
            return

        self._generation_connected = True
        logger.debug("BatchManager generation signal connection enabled")

    def _connect_current_thread(self) -> None:
        """현재 main_window의 generate_thread에 연결합니다.

        on_click_generate_once() 호출 후 새로 생성된 GenerateThread의
        generate_result 시그널을 on_generation_finished에 연결합니다.
        """
        if self._main_window is None:
            return

        if hasattr(self._main_window, 'generate_thread') and self._main_window.generate_thread is not None:
            try:
                self._main_window.generate_thread.generate_result.connect(
                    self.on_generation_finished
                )
                logger.debug("Connected to current GenerateThread.generate_result")
            except Exception as e:
                logger.error(f"Failed to connect to GenerateThread: {e}")

    def _disconnect_generation_signal(self) -> None:
        """Main_App의 생성 완료 시그널 연결을 해제합니다."""
        if self._main_window is not None and hasattr(self._main_window, 'generate_thread'):
            try:
                if self._main_window.generate_thread is not None:
                    self._main_window.generate_thread.generate_result.disconnect(
                        self.on_generation_finished
                    )
                    logger.debug("Disconnected from GenerateThread.generate_result")
            except (TypeError, RuntimeError):
                # Already disconnected or thread destroyed
                pass
        self._generation_connected = False
        logger.debug("BatchManager disconnected from generation signal")

    def _process_current_item(self) -> None:
        """현재 인덱스의 항목을 처리합니다.

        메타데이터를 파싱하고, Main_App에 설정을 적용한 후,
        생성을 트리거합니다.
        """
        if self._current_index >= self._total_count:
            self._finish_batch()
            return

        file_path = self._queue[self._current_index]
        logger.info(
            f"Processing batch item {self._current_index + 1}/{self._total_count}: "
            f"{file_path}"
        )

        try:
            # Parse metadata from the image file
            metadata = parse_image_metadata(file_path)
            if metadata is None:
                raise ValueError("메타데이터를 파싱할 수 없습니다")

            # Convert metadata to settings dict
            settings_dict = metadata.to_settings_dict()

            # Apply settings to Main_App (Req 7.1, 7.6)
            self._apply_settings_to_main_window(settings_dict, metadata)

            # Trigger generation on Main_App
            self._trigger_generation()

        except Exception as e:
            # Skip failed items and continue (Req 7.8)
            error_msg = str(e)
            logger.error(
                f"Batch item failed: {file_path} - {error_msg}"
            )
            self.batch_item_failed.emit(file_path, error_msg)
            self._advance_to_next()

    def _apply_settings_to_main_window(self, settings_dict: dict, metadata) -> None:
        """Main_App에 설정을 적용합니다.

        Args:
            settings_dict: ImageMetadata.to_settings_dict() 결과
            metadata: ImageMetadata 인스턴스 (캐릭터 프롬프트 적용용)
        """
        if self._main_window is None:
            raise ValueError("Main window reference is not set")

        # Apply basic settings via set_data (Req 7.1)
        self._main_window.set_data(settings_dict)

        # Apply character prompts if present
        if metadata.character_prompts and hasattr(self._main_window, 'character_prompts_container'):
            try:
                has_any_position = False
                characters = []
                for char in metadata.character_prompts:
                    char_entry = {
                        "prompt": char.prompt,
                        "negative_prompt": char.negative_prompt,
                    }
                    if char.position is not None:
                        char_entry["position"] = char.position
                        has_any_position = True
                    characters.append(char_entry)

                char_data = {
                    "use_ai_positions": not has_any_position,
                    "characters": characters,
                }
                self._main_window.character_prompts_container.set_data(char_data)
            except Exception as e:
                logger.warning(f"Failed to apply character prompts: {e}")

    def _trigger_generation(self) -> None:
        """Main_App에서 생성을 트리거합니다.

        Main_App의 on_click_generate_once()를 호출하여 단일 생성을 시작합니다.
        GenerateThread가 완료되면 on_generation_finished()가 호출됩니다.
        """
        if self._main_window is None:
            raise ValueError("Main window reference is not set")

        # Trigger single generation on main app
        # The main app's GenerateThread will emit generate_result when done
        if hasattr(self._main_window, 'on_click_generate_once'):
            self._main_window.on_click_generate_once()
            # Connect to the newly created GenerateThread's signal
            self._connect_current_thread()
        else:
            raise ValueError("Main window does not have on_click_generate_once method")

    def on_generation_finished(self, error_code: int, result_str: str) -> None:
        """Main_App 생성 완료 시 호출되는 슬롯.

        GenerateThread의 generate_result 시그널에 연결되어,
        각 이미지 생성 완료 후 다음 항목을 처리합니다.

        Args:
            error_code: 0이면 성공, 그 외 에러
            result_str: 생성 결과 (파일 경로 또는 에러 메시지)
        """
        if not self._is_running:
            return

        file_path = self._queue[self._current_index] if self._current_index < self._total_count else ""

        if error_code == 0:
            # Generation succeeded
            self._completed_count += 1
            logger.info(
                f"Batch item completed successfully: {file_path} "
                f"({self._completed_count}/{self._total_count})"
            )
        else:
            # Generation failed - skip and continue (Req 7.8)
            logger.error(
                f"Batch item generation failed: {file_path} - {result_str}"
            )
            self.batch_item_failed.emit(file_path, result_str)

        # Check if stop was requested (Req 7.5)
        if self._stop_requested:
            logger.info(
                f"Batch generation stopped after item {self._current_index + 1}. "
                f"Completed: {self._completed_count}/{self._total_count}"
            )
            self._finish_batch()
            return

        # Advance to next item (Req 7.6)
        self._advance_to_next()

    def _advance_to_next(self) -> None:
        """다음 항목으로 진행합니다."""
        self._current_index += 1

        if self._current_index >= self._total_count:
            self._finish_batch()
            return

        # Emit progress update (Req 7.3)
        self.progress_updated.emit(self._current_index + 1, self._total_count)

        # Process next item
        self._process_current_item()

    def _finish_batch(self) -> None:
        """배치 생성을 완료하고 상태를 초기화합니다 (Req 7.9)."""
        was_running = self._is_running
        self._is_running = False
        self._stop_requested = False

        # Disconnect from generation signal
        self._disconnect_generation_signal()

        if was_running:
            logger.info(
                f"Batch generation finished. "
                f"Completed: {self._completed_count}/{self._total_count}"
            )
            self.batch_completed.emit(self._completed_count)
