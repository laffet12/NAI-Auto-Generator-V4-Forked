"""
gallery_folder_scanner.py

Utility module for scanning a folder for top-level .png files.
Returns sorted file paths or error information for non-existent/inaccessible folders.
"""

import os
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class ScanResult:
    """Result of a folder scan operation.

    Attributes:
        file_paths: List of full paths to .png files, sorted by filename ascending.
                    Empty list if no .png files found or on error.
        error: Error message if the folder doesn't exist or is inaccessible.
               None on success (including when folder exists but has no PNGs).
    """

    file_paths: List[str]
    error: Optional[str] = None

    @property
    def success(self) -> bool:
        """True if the scan completed without error."""
        return self.error is None


def scan_folder_for_png(folder_path: str) -> ScanResult:
    """Scan a folder for top-level .png files only (no subdirectory traversal).

    Args:
        folder_path: Path to the folder to scan.

    Returns:
        ScanResult with sorted file paths on success, or error info on failure.
        Files are sorted by filename in ascending lexicographic order (case-insensitive).
        Only files with .png extension (case-insensitive) at the top level are included.
    """
    # Handle non-existent folder
    if not os.path.exists(folder_path):
        return ScanResult(
            file_paths=[],
            error=f"폴더가 존재하지 않습니다: {folder_path}",
        )

    # Handle path that is not a directory
    if not os.path.isdir(folder_path):
        return ScanResult(
            file_paths=[],
            error=f"경로가 폴더가 아닙니다: {folder_path}",
        )

    # Handle inaccessible folder
    try:
        entries = os.listdir(folder_path)
    except PermissionError:
        return ScanResult(
            file_paths=[],
            error=f"폴더에 접근할 수 없습니다: {folder_path}",
        )
    except OSError as e:
        return ScanResult(
            file_paths=[],
            error=f"폴더를 읽는 중 오류가 발생했습니다: {e}",
        )

    # Filter for top-level .png files only (no subdirectories)
    png_files = []
    for entry in entries:
        full_path = os.path.join(folder_path, entry)
        if os.path.isfile(full_path) and entry.lower().endswith(".png"):
            png_files.append(full_path)

    # Sort by filename in ascending lexicographic order (case-insensitive)
    png_files.sort(key=lambda p: os.path.basename(p).lower())

    return ScanResult(file_paths=png_files)
