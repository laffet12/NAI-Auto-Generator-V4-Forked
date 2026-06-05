"""
gallery_thumbnail_loader.py

Background worker thread for generating image thumbnails.
Loads PNG files, generates 150×150 pixel thumbnails, and emits signals
for each ready thumbnail to keep the UI responsive.
"""

from PIL import Image
from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtGui import QPixmap, QImage

from logger import get_logger

logger = get_logger()

THUMBNAIL_SIZE = (150, 150)


def _pil_image_to_qpixmap(pil_image: Image.Image) -> QPixmap:
    """Convert a PIL Image to a QPixmap.

    Args:
        pil_image: PIL Image in RGBA mode.

    Returns:
        QPixmap created from the PIL image data.
    """
    data = pil_image.tobytes("raw", "RGBA")
    qimage = QImage(data, pil_image.width, pil_image.height, QImage.Format_RGBA8888)
    # QImage references the data buffer, so we must copy before data goes out of scope
    return QPixmap.fromImage(qimage.copy())


def generate_thumbnail(file_path: str, size: tuple = THUMBNAIL_SIZE) -> QPixmap | None:
    """Generate a thumbnail QPixmap from a PNG file.

    Creates a thumbnail that fits within the specified size while maintaining
    the original aspect ratio. The resulting image is center-cropped to fill
    the exact target dimensions.

    Args:
        file_path: Path to the PNG file.
        size: Target thumbnail dimensions as (width, height). Defaults to (150, 150).

    Returns:
        QPixmap of the thumbnail, or None if the file cannot be read.
    """
    try:
        with Image.open(file_path) as img:
            img = img.convert("RGBA")

            # Calculate scaling to cover the target size (fill, then crop)
            target_w, target_h = size
            img_w, img_h = img.size

            # Scale so the smaller dimension matches the target
            scale = max(target_w / img_w, target_h / img_h)
            new_w = int(img_w * scale)
            new_h = int(img_h * scale)

            img = img.resize((new_w, new_h), Image.LANCZOS)

            # Center crop to exact target size
            left = (new_w - target_w) // 2
            top = (new_h - target_h) // 2
            img = img.crop((left, top, left + target_w, top + target_h))

            return _pil_image_to_qpixmap(img)

    except Exception as e:
        logger.warning(f"썸네일 생성 실패 (파일 건너뜀): {file_path} - {e}")
        return None


class ThumbnailLoaderThread(QThread):
    """Background thread for loading image thumbnails.

    Generates 150×150 pixel thumbnails from a list of PNG file paths and
    emits signals as each thumbnail becomes ready. Supports graceful stopping
    via the stop() method.

    Signals:
        thumbnail_ready(str, object): Emitted when a thumbnail is ready.
            Arguments are (file_path, QPixmap).
        loading_complete(): Emitted when all thumbnails have been processed.
    """

    thumbnail_ready = pyqtSignal(str, object)  # (file_path, QPixmap)
    loading_complete = pyqtSignal()

    def __init__(self, file_paths: list, size: tuple = THUMBNAIL_SIZE, parent=None):
        """Initialize the thumbnail loader thread.

        Args:
            file_paths: List of PNG file paths to generate thumbnails for.
            size: Target thumbnail size as (width, height). Defaults to (150, 150).
            parent: Optional parent QObject.
        """
        super().__init__(parent)
        self._file_paths = list(file_paths)
        self._size = size
        self._is_stopped = False

    @property
    def is_stopped(self) -> bool:
        """Whether the thread has been requested to stop."""
        return self._is_stopped

    def run(self) -> None:
        """Generate thumbnails for all file paths and emit signals.

        For each file path, generates a 150×150 thumbnail and emits
        thumbnail_ready. Skips files that cannot be read (corrupted/unreadable).
        Emits loading_complete when all files have been processed or when
        stopped early via stop().
        """
        for file_path in self._file_paths:
            if self._is_stopped:
                break

            pixmap = generate_thumbnail(file_path, self._size)
            if pixmap is not None:
                self.thumbnail_ready.emit(file_path, pixmap)

        self.loading_complete.emit()

    def stop(self) -> None:
        """Request graceful stop of thumbnail loading.

        The thread will finish processing the current file and then stop
        before starting the next one.
        """
        self._is_stopped = True
