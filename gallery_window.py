"""
gallery_window.py - 샘플 이미지 갤러리 윈도우

독립적인 비모달(non-modal) 윈도우로 샘플 이미지를 탐색하고,
메타데이터를 확인하며, 설정을 메인 앱에 적용하는 기능을 제공합니다.

Layout:
    - Top toolbar: [Folder Selection] | [Apply] | [Select All] [Deselect] | [Selection count]
    - Main area: QSplitter horizontal — ThumbnailPanel (left) | MetadataPanel (right)
    - Bottom bar: [Sequential ◉] [Random ○] | [Start Batch] [Stop] | [Progress: "0 / 0"]

Validates: Requirements 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 2.1, 2.3, 2.6, 6.4, 6.5, 6.6, 6.7, 7.2, 7.3, 7.4
"""

from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QSplitter,
    QPushButton,
    QLabel,
    QRadioButton,
    QButtonGroup,
    QFileDialog,
    QMessageBox,
    QApplication,
    QToolBar,
)
from PyQt5.QtCore import Qt, QSettings, pyqtSignal
from PyQt5.QtGui import QIcon

from gallery_thumbnail_panel import ThumbnailPanel
from gallery_metadata_panel import MetadataPanel
from gallery_folder_scanner import scan_folder_for_png
from gallery_batch_manager import BatchManager


# QSettings configuration
SETTINGS_ORG = "dcp_arca"
SETTINGS_APP = "nag_gui"

# QSettings key prefix
SETTINGS_PREFIX = "SampleGallery/"
SETTINGS_GEOMETRY = SETTINGS_PREFIX + "geometry"
SETTINGS_FOLDER_PATH = SETTINGS_PREFIX + "folder_path"
SETTINGS_SPLITTER_STATE = SETTINGS_PREFIX + "splitter_state"

# Window defaults
DEFAULT_WIDTH = 800
DEFAULT_HEIGHT = 600
MIN_WIDTH = 400
MIN_HEIGHT = 300


class SampleGalleryWindow(QWidget):
    """샘플 이미지 갤러리의 최상위 윈도우.

    비모달(non-modal) 독립 윈도우로 동작하며, OS 작업 표시줄에
    별도 항목으로 표시됩니다.

    Args:
        main_window: NAIAutoGeneratorWindow 인스턴스 (설정 적용/배치 생성용)
        parent: 부모 위젯 (기본값 None)
    """

    settings_applied = pyqtSignal(dict)  # Emitted when settings are applied to main app

    def __init__(self, main_window=None, parent=None):
        super().__init__(parent)
        self._main_window = main_window
        self._current_folder = ""
        self._current_file_paths = []

        # Set window flags for independent non-modal window (Req 1.1)
        self.setWindowFlags(Qt.Window)
        self.setWindowTitle("Sample Image Gallery")
        self.setMinimumSize(MIN_WIDTH, MIN_HEIGHT)
        self.resize(DEFAULT_WIDTH, DEFAULT_HEIGHT)

        self._setup_ui()
        self._setup_batch_manager()
        self._connect_signals()

    def _setup_ui(self) -> None:
        """UI 구성요소를 초기화합니다."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(4, 4, 4, 4)
        main_layout.setSpacing(4)

        # --- Top toolbar ---
        toolbar_layout = QHBoxLayout()
        toolbar_layout.setContentsMargins(0, 0, 0, 0)
        toolbar_layout.setSpacing(4)

        # Folder selection button (Req 2.1)
        self._btn_folder = QPushButton("📁 폴더 선택")
        self._btn_folder.setToolTip("샘플 이미지 폴더를 선택합니다")
        toolbar_layout.addWidget(self._btn_folder)

        # Apply button (Req 5.1)
        self._btn_apply = QPushButton("✅ Apply")
        self._btn_apply.setToolTip("선택된 이미지의 설정을 메인 앱에 적용합니다")
        toolbar_layout.addWidget(self._btn_apply)

        # Separator
        toolbar_layout.addSpacing(8)

        # Select All button (Req 6.5)
        self._btn_select_all = QPushButton("전체 선택")
        self._btn_select_all.setToolTip("모든 이미지를 선택합니다")
        toolbar_layout.addWidget(self._btn_select_all)

        # Deselect button (Req 6.6)
        self._btn_deselect = QPushButton("선택 해제")
        self._btn_deselect.setToolTip("모든 선택을 해제합니다")
        toolbar_layout.addWidget(self._btn_deselect)

        # Selection count label (Req 6.4)
        self._lbl_selection_count = QLabel("0개 선택됨")
        toolbar_layout.addWidget(self._lbl_selection_count)

        toolbar_layout.addStretch()
        main_layout.addLayout(toolbar_layout)

        # --- Main area: Splitter with ThumbnailPanel and MetadataPanel ---
        self._splitter = QSplitter(Qt.Horizontal)

        # Left panel: ThumbnailPanel (~60%)
        self._thumbnail_panel = ThumbnailPanel()
        self._splitter.addWidget(self._thumbnail_panel)

        # Right panel: MetadataPanel (~40%)
        self._metadata_panel = MetadataPanel()
        self._splitter.addWidget(self._metadata_panel)

        # Set initial splitter proportions (~60% / ~40%)
        self._splitter.setSizes([480, 320])
        self._splitter.setStretchFactor(0, 6)
        self._splitter.setStretchFactor(1, 4)

        main_layout.addWidget(self._splitter, stretch=1)

        # --- Bottom bar: Batch generation controls ---
        bottom_layout = QHBoxLayout()
        bottom_layout.setContentsMargins(0, 0, 0, 0)
        bottom_layout.setSpacing(4)

        # Mode radio buttons (Req 7.2)
        self._radio_sequential = QRadioButton("Sequential")
        self._radio_random = QRadioButton("Random")
        self._radio_sequential.setChecked(True)  # Default: sequential

        self._mode_group = QButtonGroup(self)
        self._mode_group.addButton(self._radio_sequential, 0)
        self._mode_group.addButton(self._radio_random, 1)

        bottom_layout.addWidget(self._radio_sequential)
        bottom_layout.addWidget(self._radio_random)

        # Separator
        bottom_layout.addSpacing(12)

        # Start Batch button (Req 7.1)
        self._btn_start_batch = QPushButton("▶ Start Batch")
        self._btn_start_batch.setToolTip("선택된 이미지들로 배치 생성을 시작합니다")
        bottom_layout.addWidget(self._btn_start_batch)

        # Stop button (Req 7.4, 7.5)
        self._btn_stop_batch = QPushButton("⏹ Stop")
        self._btn_stop_batch.setToolTip("배치 생성을 중지합니다")
        self._btn_stop_batch.setEnabled(False)
        bottom_layout.addWidget(self._btn_stop_batch)

        # Separator
        bottom_layout.addSpacing(12)

        # Progress label (Req 7.3)
        self._lbl_progress = QLabel("0 / 0")
        bottom_layout.addWidget(self._lbl_progress)

        bottom_layout.addStretch()
        main_layout.addLayout(bottom_layout)

    def _connect_signals(self) -> None:
        """버튼 및 패널 시그널을 연결합니다."""
        # Toolbar buttons
        self._btn_folder.clicked.connect(self._open_folder)
        self._btn_apply.clicked.connect(self._apply_selected)
        self._btn_select_all.clicked.connect(self._thumbnail_panel.select_all)
        self._btn_deselect.clicked.connect(self._thumbnail_panel.clear_selection)

        # Batch controls
        self._btn_start_batch.clicked.connect(self._start_batch)
        self._btn_stop_batch.clicked.connect(self._stop_batch)

        # ThumbnailPanel signals -> MetadataPanel updates
        self._thumbnail_panel.image_selected.connect(self._on_image_selected)
        self._thumbnail_panel.selection_changed.connect(self._on_selection_changed)

    def _setup_batch_manager(self) -> None:
        """BatchManager를 생성하고 시그널을 연결합니다."""
        self._batch_manager = BatchManager(self._main_window, parent=self)

        # Wire BatchManager signals to gallery UI updates (Req 7.3, 7.9)
        self._batch_manager.progress_updated.connect(self.set_batch_progress)
        self._batch_manager.batch_completed.connect(self._on_batch_completed)
        self._batch_manager.batch_item_failed.connect(self._on_batch_item_failed)

    def _open_folder(self) -> None:
        """폴더 선택 다이얼로그를 표시하고 이미지를 로드합니다 (Req 2.1)."""
        # Use last folder as starting directory if available
        start_dir = self._current_folder if self._current_folder else ""

        folder_path = QFileDialog.getExistingDirectory(
            self,
            "샘플 이미지 폴더 선택",
            start_dir,
        )

        if folder_path:
            self._load_folder(folder_path)

    def _load_folder(self, folder_path: str) -> None:
        """폴더를 스캔하고 썸네일을 로드합니다 (Req 2.2, 2.6).

        Args:
            folder_path: 스캔할 폴더 경로
        """
        result = scan_folder_for_png(folder_path)

        if not result.success:
            # Folder doesn't exist or is inaccessible (Req 2.4)
            QMessageBox.warning(
                self,
                "폴더 오류",
                f"폴더를 열 수 없습니다:\n{result.error}",
            )
            return

        # Save folder path to QSettings (Req 2.6)
        self._current_folder = folder_path
        settings = QSettings(SETTINGS_ORG, SETTINGS_APP)
        settings.setValue(SETTINGS_FOLDER_PATH, folder_path)

        self._current_file_paths = result.file_paths

        if not result.file_paths:
            # No PNG files found (Req 2.5)
            self._thumbnail_panel.set_images([])
            self._metadata_panel.clear()
            self._update_selection_count(0)
            return

        # Load thumbnails
        self._thumbnail_panel.set_images(result.file_paths)
        self._metadata_panel.clear()
        self._update_selection_count(0)

    def _on_image_selected(self, file_path: str) -> None:
        """썸네일 클릭 시 MetadataPanel을 업데이트합니다 (Req 4.1).

        Args:
            file_path: 선택된 이미지의 파일 경로
        """
        self._metadata_panel.display_image(file_path)

    def _on_selection_changed(self, selected_paths: list) -> None:
        """선택 변경 시 선택 수 라벨을 업데이트합니다 (Req 6.4).

        Args:
            selected_paths: 현재 선택된 파일 경로 목록
        """
        self._update_selection_count(len(selected_paths))

    def _update_selection_count(self, count: int) -> None:
        """선택 수 라벨을 업데이트합니다 (Req 6.4).

        Args:
            count: 현재 선택된 이미지 수
        """
        self._lbl_selection_count.setText(f"{count}개 선택됨")

    def _apply_selected(self) -> None:
        """선택된 이미지의 설정을 메인 앱에 적용합니다.

        첫 번째 선택된 이미지의 메타데이터를 파싱하여 Main_App에 적용합니다.

        Validates: Requirements 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 5.8
        """
        from gallery_metadata_parser import parse_image_metadata

        # Req 5.5: 선택된 이미지가 없으면 경고
        selected = self._thumbnail_panel.get_selected()
        if not selected:
            QMessageBox.warning(
                self,
                "선택 없음",
                "적용할 이미지를 선택하세요.",
            )
            return

        # 첫 번째 선택된 파일의 메타데이터를 파싱
        file_path = selected[0]
        metadata = parse_image_metadata(file_path)

        # Req 5.6: 메타데이터가 없으면 경고
        if metadata is None:
            QMessageBox.warning(
                self,
                "메타데이터 없음",
                "선택된 이미지에서 NovelAI 메타데이터를 읽을 수 없습니다.",
            )
            return

        # Main_App이 유효한지 확인
        if self._main_window is None:
            QMessageBox.warning(
                self,
                "오류",
                "메인 앱 연결이 없습니다.",
            )
            return

        # Req 5.1, 5.2, 5.8: to_settings_dict()로 변환하여 set_data() 호출
        # to_settings_dict()는 값이 존재하는 필드만 포함하므로
        # set_data()에서 누락된 필드는 기존 값을 유지함
        settings_dict = metadata.to_settings_dict()
        self._main_window.set_data(settings_dict)

        # Req 5.3: 캐릭터 프롬프트 데이터 적용
        if metadata.character_prompts and hasattr(self._main_window, 'character_prompts_container'):
            characters = []
            has_any_position = False
            for char in metadata.character_prompts:
                character = {
                    "prompt": char.prompt,
                    "negative_prompt": char.negative_prompt,
                    "position": char.position,
                }
                if char.position is not None:
                    has_any_position = True
                characters.append(character)

            # 위치 정보가 하나라도 있으면 use_ai_positions=False로 설정하여
            # Position 탭을 활성화하고 사용자가 위치를 확인/편집할 수 있게 함
            use_ai_positions = not has_any_position

            character_data = {
                "use_ai_positions": use_ai_positions,
                "characters": characters,
            }
            self._main_window.character_prompts_container.set_data(character_data)

        # Req 5.4: 모델 정보가 있으면 set_data에서 이미 처리됨
        # (to_settings_dict()가 "model" 키를 포함하고, set_data()가 모델 콤보박스를 설정함)

        # 시그널 발행
        self.settings_applied.emit(settings_dict)

        # Req 5.7: 상태바에 완료 메시지 표시
        if hasattr(self._main_window, 'statusBar'):
            self._main_window.statusBar().showMessage(
                "갤러리에서 설정이 적용되었습니다.", 5000
            )

    def _start_batch(self) -> None:
        """배치 생성을 시작합니다 (Req 7.1, 7.3, 7.4).

        선택된 이미지들의 메타데이터를 사용하여 순차/랜덤 배치 생성을 시작합니다.
        """
        selected = self._thumbnail_panel.get_selected()
        if len(selected) < 2:
            QMessageBox.warning(
                self,
                "선택 부족",
                "배치 생성에는 최소 2개 이미지를 선택해야 합니다.",
            )
            return

        # Get batch mode from radio buttons (Req 7.2)
        mode = self.get_batch_mode()

        # Update UI to running state (Req 7.4)
        self.set_batch_running(True)

        # Start the batch via BatchManager
        try:
            self._batch_manager.start(selected, mode)
        except Exception as e:
            # If start fails, reset UI
            self.set_batch_running(False)
            QMessageBox.warning(
                self,
                "배치 시작 오류",
                f"배치 생성을 시작할 수 없습니다:\n{str(e)}",
            )

    def _stop_batch(self) -> None:
        """배치 생성을 중지합니다 (Req 7.5).

        현재 진행 중인 생성이 완료된 후 배치를 중단합니다.
        """
        self._batch_manager.stop()

    def _on_batch_completed(self, completed_count: int) -> None:
        """배치 생성 완료 시 UI를 초기화합니다 (Req 7.9).

        Args:
            completed_count: 완료된 항목 수
        """
        # Reset UI state
        self.set_batch_running(False)
        self.set_batch_progress(0, 0)

        # Show completion message
        total = self._batch_manager._total_count
        QMessageBox.information(
            self,
            "배치 완료",
            f"배치 생성이 완료되었습니다.\n완료: {completed_count}/{total}",
        )

    def _on_batch_item_failed(self, file_path: str, error_message: str) -> None:
        """배치 항목 실패 시 로깅합니다 (Req 7.8).

        Args:
            file_path: 실패한 파일 경로
            error_message: 에러 메시지
        """
        # Log the failure (could also display in status bar)
        pass

    def get_batch_mode(self) -> str:
        """현재 선택된 배치 모드를 반환합니다.

        Returns:
            'sequential' 또는 'random'
        """
        if self._radio_random.isChecked():
            return "random"
        return "sequential"

    def set_batch_progress(self, current: int, total: int) -> None:
        """배치 진행 상황 라벨을 업데이트합니다 (Req 7.3).

        Args:
            current: 현재 진행 중인 이미지 번호
            total: 전체 이미지 수
        """
        self._lbl_progress.setText(f"{current} / {total}")

    def set_batch_running(self, running: bool) -> None:
        """배치 실행 상태에 따라 UI 활성/비활성화를 전환합니다 (Req 7.4).

        Args:
            running: True면 배치 실행 중, False면 대기 상태
        """
        self._btn_start_batch.setEnabled(not running)
        self._btn_stop_batch.setEnabled(running)
        self._radio_sequential.setEnabled(not running)
        self._radio_random.setEnabled(not running)

    def showEvent(self, event) -> None:
        """윈도우 표시 시 QSettings에서 geometry를 복원합니다 (Req 1.6, 1.7)."""
        super().showEvent(event)
        self._restore_geometry()

    def closeEvent(self, event) -> None:
        """윈도우 닫기 시 geometry를 QSettings에 저장합니다 (Req 1.5)."""
        self._save_geometry()
        super().closeEvent(event)

    def _save_geometry(self) -> None:
        """현재 윈도우 geometry와 splitter 상태를 QSettings에 저장합니다."""
        settings = QSettings(SETTINGS_ORG, SETTINGS_APP)
        settings.setValue(SETTINGS_GEOMETRY, self.saveGeometry())
        settings.setValue(SETTINGS_SPLITTER_STATE, self._splitter.saveState())

    def _restore_geometry(self) -> None:
        """QSettings에서 geometry를 복원하고 화면 범위 내로 클램핑합니다 (Req 1.6, 1.7)."""
        settings = QSettings(SETTINGS_ORG, SETTINGS_APP)

        # Restore geometry
        geometry_data = settings.value(SETTINGS_GEOMETRY)
        if geometry_data is not None:
            self.restoreGeometry(geometry_data)

            # Clamp position within available screen bounds (Req 1.6)
            self._clamp_to_screen()

        # Enforce minimum size (Req 1.7)
        if self.width() < MIN_WIDTH or self.height() < MIN_HEIGHT:
            self.resize(
                max(self.width(), MIN_WIDTH),
                max(self.height(), MIN_HEIGHT),
            )

        # Restore splitter state
        splitter_state = settings.value(SETTINGS_SPLITTER_STATE)
        if splitter_state is not None:
            self._splitter.restoreState(splitter_state)

        # Auto-load last folder (Req 2.3)
        saved_folder = settings.value(SETTINGS_FOLDER_PATH, "")
        if saved_folder and self._current_folder == "":
            self._load_folder(saved_folder)

    def _clamp_to_screen(self) -> None:
        """윈도우 위치를 사용 가능한 화면 영역 내로 클램핑합니다 (Req 1.6).

        저장된 위치가 현재 화면 밖인 경우 화면 중앙에 기본 크기로 표시합니다.
        """
        screen = QApplication.primaryScreen()
        if screen is None:
            return

        available_geometry = screen.availableGeometry()
        window_rect = self.frameGeometry()

        # Check if window is completely outside available screen area
        if not available_geometry.intersects(window_rect):
            # Position at center with default size
            self.resize(DEFAULT_WIDTH, DEFAULT_HEIGHT)
            center = available_geometry.center()
            self.move(
                center.x() - DEFAULT_WIDTH // 2,
                center.y() - DEFAULT_HEIGHT // 2,
            )
            return

        # Clamp position to keep window within screen bounds
        x = self.x()
        y = self.y()
        w = self.width()
        h = self.height()

        # Ensure the window is within screen boundaries
        if x < available_geometry.x():
            x = available_geometry.x()
        if y < available_geometry.y():
            y = available_geometry.y()
        if x + w > available_geometry.x() + available_geometry.width():
            x = available_geometry.x() + available_geometry.width() - w
        if y + h > available_geometry.y() + available_geometry.height():
            y = available_geometry.y() + available_geometry.height() - h

        # Final safety check - ensure x,y not negative relative to screen
        x = max(x, available_geometry.x())
        y = max(y, available_geometry.y())

        if x != self.x() or y != self.y():
            self.move(x, y)
