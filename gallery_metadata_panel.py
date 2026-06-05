"""
gallery_metadata_panel.py - 갤러리 메타데이터 패널 위젯

선택된 이미지의 확대 미리보기와 메타데이터 텍스트를 표시하는 패널.
이미지 선택 시 미리보기(비율 유지)와 메타데이터 키-값 쌍을 보여주며,
선택 없을 때는 안내 메시지를 표시합니다.

Validates: Requirements 4.1, 4.2, 4.3, 4.5, 4.6, 4.7
"""

from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QScrollArea,
    QTextEdit,
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap

from gallery_metadata_parser import parse_image_metadata, serialize_metadata
from logger import get_logger

logger = get_logger()

# Placeholder messages
MSG_NO_SELECTION = "이미지를 선택하세요"
MSG_NO_METADATA = "메타데이터를 읽을 수 없습니다"


class MetadataPanel(QWidget):
    """선택된 이미지의 확대 미리보기와 메타데이터를 표시하는 패널.

    States:
        - No selection: 안내 메시지 표시 (Req 4.7)
        - Selected with metadata: 확대 미리보기 + 포맷된 메타데이터 (Req 4.1, 4.2, 4.3)
        - Selected without metadata: 이미지 미리보기 + "메타데이터를 읽을 수 없습니다" (Req 4.5)
        - Preview maintains aspect ratio, scaled to panel width (Req 4.6)
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_pixmap = None
        self._setup_ui()

    def _setup_ui(self):
        """UI 구성요소를 초기화합니다."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Scroll area to contain preview + metadata when they exceed panel height
        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        # Container widget inside scroll area
        self._container = QWidget()
        self._container_layout = QVBoxLayout(self._container)
        self._container_layout.setContentsMargins(8, 8, 8, 8)
        self._container_layout.setSpacing(8)

        # Preview image label
        self._preview_label = QLabel()
        self._preview_label.setAlignment(Qt.AlignCenter)
        self._preview_label.setMinimumHeight(100)
        self._container_layout.addWidget(self._preview_label)

        # Metadata text display
        self._metadata_text = QTextEdit()
        self._metadata_text.setReadOnly(True)
        self._metadata_text.setLineWrapMode(QTextEdit.WidgetWidth)
        self._metadata_text.setMinimumHeight(100)
        self._container_layout.addWidget(self._metadata_text)

        self._container_layout.addStretch()

        self._scroll_area.setWidget(self._container)
        layout.addWidget(self._scroll_area)

        # Initialize to placeholder state
        self.clear()

    def display_image(self, file_path: str) -> None:
        """이미지를 로드하여 미리보기를 표시하고, 메타데이터를 파싱하여 표시합니다.

        Args:
            file_path: 표시할 이미지의 파일 경로
        """
        # Load and display preview image (Req 4.6)
        pixmap = QPixmap(file_path)
        if pixmap.isNull():
            self._preview_label.setText(MSG_NO_SELECTION)
            self._metadata_text.setText(MSG_NO_METADATA)
            return

        self._current_pixmap = pixmap
        self._update_preview()

        # Parse metadata (Req 4.1, 4.2, 4.3, 4.5)
        metadata = parse_image_metadata(file_path)
        if metadata is None:
            # Image loaded but no metadata (Req 4.5)
            self._metadata_text.setText(MSG_NO_METADATA)
        else:
            # Display formatted metadata (Req 4.2, 4.3)
            display_text = serialize_metadata(metadata)
            self._metadata_text.setText(display_text)

    def clear(self) -> None:
        """패널을 초기 상태로 리셋합니다 (Req 4.7).

        미리보기 영역에 안내 메시지를 표시하고 메타데이터 영역을 비웁니다.
        """
        self._current_pixmap = None
        self._preview_label.setPixmap(QPixmap())
        self._preview_label.setText(MSG_NO_SELECTION)
        self._metadata_text.clear()

    def _update_preview(self) -> None:
        """현재 로드된 이미지의 미리보기를 패널 너비에 맞춰 업데이트합니다.

        비율을 유지하면서 패널 너비에 맞게 축소/확대합니다 (Req 4.6).
        """
        if self._current_pixmap is None or self._current_pixmap.isNull():
            return

        # Calculate available width (scroll area viewport width minus margins)
        available_width = self._scroll_area.viewport().width() - 16  # account for margins
        if available_width <= 0:
            available_width = self.width() - 16

        # Scale pixmap to fit panel width, maintaining aspect ratio
        scaled_pixmap = self._current_pixmap.scaledToWidth(
            max(available_width, 50),
            Qt.SmoothTransformation,
        )
        self._preview_label.setPixmap(scaled_pixmap)
        self._preview_label.setText("")  # Clear placeholder text when pixmap is set

    def resizeEvent(self, event):
        """패널 크기 변경 시 미리보기 이미지를 다시 스케일링합니다."""
        super().resizeEvent(event)
        self._update_preview()
