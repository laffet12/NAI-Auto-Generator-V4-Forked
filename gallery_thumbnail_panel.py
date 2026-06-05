"""
gallery_thumbnail_panel.py - 갤러리 썸네일 패널 위젯

스크롤 가능한 격자 레이아웃으로 이미지 썸네일을 표시하는 패널.
단일 클릭 선택, Ctrl+클릭 다중 선택, 로딩 플레이스홀더,
윈도우 너비에 따른 자동 열 수 조정을 지원합니다.

Validates: Requirements 3.1, 3.2, 3.3, 3.5, 4.1, 4.4, 6.1, 6.2, 6.3
"""

from PyQt5.QtCore import Qt, pyqtSignal, QSize
from PyQt5.QtGui import QPixmap, QPainter, QColor, QPen
from PyQt5.QtWidgets import (
    QWidget,
    QScrollArea,
    QGridLayout,
    QLabel,
    QVBoxLayout,
    QSizePolicy,
)

from gallery_thumbnail_loader import ThumbnailLoaderThread, THUMBNAIL_SIZE


# Constants
THUMBNAIL_WIDTH = THUMBNAIL_SIZE[0]
THUMBNAIL_HEIGHT = THUMBNAIL_SIZE[1]
THUMBNAIL_SPACING = 8
BORDER_WIDTH = 3
SINGLE_SELECT_COLOR = QColor("#2196F3")  # Blue border for single selection
MULTI_SELECT_COLOR = QColor("#4CAF50")   # Green border for multi-selection
PLACEHOLDER_COLOR = QColor("#E0E0E0")    # Gray placeholder


def compute_grid_columns(available_width: int, thumbnail_width: int = THUMBNAIL_WIDTH,
                         spacing: int = THUMBNAIL_SPACING, border_width: int = BORDER_WIDTH,
                         min_columns: int = 2) -> int:
    """Compute the number of grid columns based on available width.

    The grid must always have at least min_columns columns regardless of width.

    Args:
        available_width: Available width in pixels for the grid.
        thumbnail_width: Width of each thumbnail in pixels.
        spacing: Spacing between thumbnails in pixels.
        border_width: Border width around thumbnails in pixels.
        min_columns: Minimum number of columns (default 2).

    Returns:
        Number of columns (at least min_columns).

    Validates: Requirements 3.2
    """
    cell_width = thumbnail_width + (border_width * 2) + spacing
    if cell_width <= 0:
        return min_columns
    columns = max(available_width // cell_width, min_columns)
    return columns


class ThumbnailWidget(QLabel):
    """Individual thumbnail widget with selection highlighting.

    Displays a thumbnail image (or loading placeholder) and applies
    a colored border when selected.
    """

    clicked = pyqtSignal(str, object)  # (file_path, QMouseEvent)

    def __init__(self, file_path: str, parent=None):
        super().__init__(parent)
        self._file_path = file_path
        self._pixmap = None
        self._is_selected = False
        self._is_loading = True
        self._selection_color = SINGLE_SELECT_COLOR

        self.setFixedSize(
            THUMBNAIL_WIDTH + BORDER_WIDTH * 2,
            THUMBNAIL_HEIGHT + BORDER_WIDTH * 2,
        )
        self.setAlignment(Qt.AlignCenter)
        self._show_placeholder()

    @property
    def file_path(self) -> str:
        return self._file_path

    @property
    def is_selected(self) -> bool:
        return self._is_selected

    def set_selected(self, selected: bool, color: QColor = None) -> None:
        """Set selection state and update visual indicator."""
        self._is_selected = selected
        if color is not None:
            self._selection_color = color
        self._update_display()

    def set_thumbnail(self, pixmap: QPixmap) -> None:
        """Set the thumbnail image, replacing the placeholder."""
        self._pixmap = pixmap
        self._is_loading = False
        self._update_display()

    def _show_placeholder(self) -> None:
        """Display a gray loading placeholder."""
        placeholder = QPixmap(THUMBNAIL_WIDTH, THUMBNAIL_HEIGHT)
        placeholder.fill(PLACEHOLDER_COLOR)
        self._pixmap = placeholder
        self._update_display()

    def _update_display(self) -> None:
        """Update the displayed pixmap with selection border if needed."""
        if self._pixmap is None:
            return

        # Create a pixmap with border space
        total_w = THUMBNAIL_WIDTH + BORDER_WIDTH * 2
        total_h = THUMBNAIL_HEIGHT + BORDER_WIDTH * 2
        display = QPixmap(total_w, total_h)
        display.fill(Qt.transparent)

        painter = QPainter(display)

        # Draw border if selected
        if self._is_selected:
            pen = QPen(self._selection_color, BORDER_WIDTH)
            painter.setPen(pen)
            half_border = BORDER_WIDTH / 2
            painter.drawRect(
                int(half_border), int(half_border),
                int(total_w - BORDER_WIDTH), int(total_h - BORDER_WIDTH),
            )
        else:
            # Draw a subtle default border
            pen = QPen(QColor("#CCCCCC"), 1)
            painter.setPen(pen)
            painter.drawRect(BORDER_WIDTH - 1, BORDER_WIDTH - 1,
                             THUMBNAIL_WIDTH + 1, THUMBNAIL_HEIGHT + 1)

        # Draw thumbnail image centered within border
        painter.drawPixmap(BORDER_WIDTH, BORDER_WIDTH, self._pixmap)
        painter.end()

        self.setPixmap(display)

    def mousePressEvent(self, event):
        """Emit clicked signal with the event for modifier key detection."""
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self._file_path, event)
        super().mousePressEvent(event)


class ThumbnailPanel(QWidget):
    """Scrollable grid panel displaying image thumbnails.

    Supports single-click selection, Ctrl+click multi-selection,
    loading placeholders, and auto-adjusting grid columns.

    Signals:
        image_selected(str): Emitted on single click with the file path.
        selection_changed(list): Emitted when multi-selection changes
            with list of selected file paths.
    """

    image_selected = pyqtSignal(str)       # Single selection: file_path
    selection_changed = pyqtSignal(list)   # Multi-selection: list of file paths

    def __init__(self, parent=None):
        super().__init__(parent)
        self._file_paths = []
        self._thumbnail_widgets = {}  # file_path -> ThumbnailWidget
        self._selected_paths = []     # Ordered list of selected file paths
        self._loader_thread = None
        self._columns = 2

        self._setup_ui()

    def _setup_ui(self) -> None:
        """Set up the scrollable grid layout."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Scroll area containing the grid
        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        # Container widget inside scroll area
        self._grid_container = QWidget()
        self._grid_layout = QGridLayout(self._grid_container)
        self._grid_layout.setSpacing(THUMBNAIL_SPACING)
        self._grid_layout.setContentsMargins(
            THUMBNAIL_SPACING, THUMBNAIL_SPACING,
            THUMBNAIL_SPACING, THUMBNAIL_SPACING,
        )

        self._scroll_area.setWidget(self._grid_container)
        layout.addWidget(self._scroll_area)

    def set_images(self, file_paths: list) -> None:
        """Set the list of images to display (triggers async thumbnail loading).

        Clears existing thumbnails, creates placeholders for each file,
        and starts background thumbnail loading.

        Args:
            file_paths: List of PNG file paths to display as thumbnails.
        """
        # Stop any existing loader
        self._stop_loader()

        # Clear existing widgets
        self._clear_grid()
        self._file_paths = list(file_paths)
        self._selected_paths = []
        self._thumbnail_widgets = {}

        if not self._file_paths:
            return

        # Create placeholder widgets for all files
        self._columns = compute_grid_columns(self._get_available_width())
        for i, file_path in enumerate(self._file_paths):
            widget = ThumbnailWidget(file_path)
            widget.clicked.connect(self._on_thumbnail_clicked)
            self._thumbnail_widgets[file_path] = widget
            row = i // self._columns
            col = i % self._columns
            self._grid_layout.addWidget(widget, row, col)

        # Start background thumbnail loading
        self._loader_thread = ThumbnailLoaderThread(self._file_paths)
        self._loader_thread.thumbnail_ready.connect(self._on_thumbnail_ready)
        self._loader_thread.loading_complete.connect(self._on_loading_complete)
        self._loader_thread.start()

    def get_selected(self) -> list:
        """Return currently selected file paths.

        Returns:
            List of selected file path strings.
        """
        return list(self._selected_paths)

    def select_all(self) -> None:
        """Select all loaded images.

        Validates: Requirements 6.5
        """
        if not self._file_paths:
            return

        self._selected_paths = list(self._file_paths)
        self._update_all_selection_visuals()
        self.selection_changed.emit(list(self._selected_paths))

    def clear_selection(self) -> None:
        """Deselect all images.

        Validates: Requirements 6.6
        """
        self._selected_paths = []
        self._update_all_selection_visuals()
        self.selection_changed.emit([])

    def resizeEvent(self, event) -> None:
        """Handle resize to adjust grid columns.

        Validates: Requirements 3.2
        """
        super().resizeEvent(event)
        new_columns = compute_grid_columns(self._get_available_width())
        if new_columns != self._columns and self._file_paths:
            self._columns = new_columns
            self._relayout_grid()

    def _get_available_width(self) -> int:
        """Get available width for the grid layout."""
        # Account for scroll bar width and margins
        scroll_bar_width = self._scroll_area.verticalScrollBar().sizeHint().width()
        available = self._scroll_area.viewport().width()
        if available <= 0:
            # Fallback to widget width minus some padding
            available = self.width() - scroll_bar_width - THUMBNAIL_SPACING * 2
        return max(available, 100)

    def _relayout_grid(self) -> None:
        """Reorganize thumbnails in the grid with updated column count."""
        # Remove all widgets from grid (without deleting them)
        for i in reversed(range(self._grid_layout.count())):
            item = self._grid_layout.itemAt(i)
            if item and item.widget():
                self._grid_layout.removeWidget(item.widget())

        # Re-add widgets in new layout
        for i, file_path in enumerate(self._file_paths):
            widget = self._thumbnail_widgets.get(file_path)
            if widget:
                row = i // self._columns
                col = i % self._columns
                self._grid_layout.addWidget(widget, row, col)

    def _clear_grid(self) -> None:
        """Remove and delete all thumbnail widgets from the grid."""
        for widget in self._thumbnail_widgets.values():
            widget.setParent(None)
            widget.deleteLater()
        self._thumbnail_widgets = {}

        # Clear grid layout
        while self._grid_layout.count():
            item = self._grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _stop_loader(self) -> None:
        """Stop the thumbnail loader thread if running."""
        if self._loader_thread is not None and self._loader_thread.isRunning():
            self._loader_thread.stop()
            self._loader_thread.wait(3000)  # Wait up to 3 seconds
            self._loader_thread = None

    def _on_thumbnail_ready(self, file_path: str, pixmap: object) -> None:
        """Handle a thumbnail becoming ready from the loader thread.

        Validates: Requirements 3.5
        """
        widget = self._thumbnail_widgets.get(file_path)
        if widget and isinstance(pixmap, QPixmap):
            widget.set_thumbnail(pixmap)

    def _on_loading_complete(self) -> None:
        """Handle thumbnail loading completion."""
        pass  # Could emit a signal or update UI state if needed

    def _on_thumbnail_clicked(self, file_path: str, event) -> None:
        """Handle thumbnail click with selection logic.

        Single click: select one image, deselect others.
        Ctrl+click: toggle selection on clicked image.

        Validates: Requirements 4.1, 4.4, 6.1, 6.2
        """
        ctrl_pressed = event.modifiers() & Qt.ControlModifier

        if ctrl_pressed:
            # Ctrl+click: toggle multi-selection
            if file_path in self._selected_paths:
                self._selected_paths.remove(file_path)
            else:
                self._selected_paths.append(file_path)
            self._update_all_selection_visuals()
            self.selection_changed.emit(list(self._selected_paths))
            # Also emit image_selected for the clicked image (metadata display)
            self.image_selected.emit(file_path)
        else:
            # Single click: select only this image
            self._selected_paths = [file_path]
            self._update_all_selection_visuals()
            self.image_selected.emit(file_path)
            self.selection_changed.emit(list(self._selected_paths))

    def _update_all_selection_visuals(self) -> None:
        """Update selection visual indicators on all thumbnail widgets.

        Uses blue border for single selection, green for multi-selection.

        Validates: Requirements 4.4, 6.3
        """
        is_multi = len(self._selected_paths) > 1
        color = MULTI_SELECT_COLOR if is_multi else SINGLE_SELECT_COLOR

        for file_path, widget in self._thumbnail_widgets.items():
            selected = file_path in self._selected_paths
            widget.set_selected(selected, color)

    def closeEvent(self, event) -> None:
        """Clean up loader thread on close."""
        self._stop_loader()
        super().closeEvent(event)

    def destroy(self, *args, **kwargs) -> None:
        """Ensure loader thread is stopped on destruction."""
        self._stop_loader()
        super().destroy(*args, **kwargs)
