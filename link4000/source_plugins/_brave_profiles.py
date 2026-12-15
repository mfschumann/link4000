"""Shared helpers for Brave browser profile discovery and entry deduplication."""

from __future__ import annotations

import os
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from link4000.data.loader_types import SourceEntry


def get_brave_user_data_dir() -> Path | None:
    """Return the Brave User Data directory for the current platform if it exists.

    Returns:
        Path to the Brave user data directory, or None if the platform is
        unsupported or the directory does not exist.
    """
    if sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        if not local_app_data:
            return None
        user_data_dir = (
            Path(local_app_data) / "BraveSoftware" / "Brave-Browser" / "User Data"
        )
    elif sys.platform.startswith("linux"):
        user_data_dir = Path.home() / ".config" / "BraveSoftware" / "Brave-Browser"
    elif sys.platform == "darwin":
        user_data_dir = (
            Path.home()
            / "Library"
            / "Application Support"
            / "BraveSoftware"
            / "Brave-Browser"
        )
    else:
        return None

    return user_data_dir if user_data_dir.is_dir() else None


def _profile_sort_key(profile_dir: Path) -> tuple[int, int, str]:
    """Return a deterministic sort key placing Default before numbered Profile dirs."""
    name = profile_dir.name
    if name == "Default":
        return (0, 0, name)
    suffix = name.removeprefix("Profile ")
    if suffix.isdigit():
        return (1, int(suffix), name)
    return (2, 0, name)


def get_brave_profile_files(filename: str) -> list[Path]:
    """Return existing data files (e.g., Bookmarks or History) across Brave profiles.

    Scans the ``Default`` directory and any ``Profile *`` directories inside
    Brave's User Data directory, skipping system/guest directories.

    Args:
        filename: File name inside each profile directory (e.g., ``"Bookmarks"``).

    Returns:
        List of existing file paths ordered by profile name.
    """
    user_data_dir = get_brave_user_data_dir()
    if user_data_dir is None:
        return []

    profile_dirs = [
        entry
        for entry in user_data_dir.iterdir()
        if entry.is_dir()
        and (entry.name == "Default" or entry.name.startswith("Profile "))
    ]
    profile_dirs.sort(key=_profile_sort_key)

    files: list[Path] = []
    for profile_dir in profile_dirs:
        candidate = profile_dir / filename
        if candidate.is_file():
            files.append(candidate)
    return files


def merge_and_deduplicate_entries(
    entries: list[SourceEntry],
    sort_key: Callable[[SourceEntry], datetime],
) -> list[SourceEntry]:
    """Sort entries newest first and deduplicate by case-insensitive URL.

    Sorting before deduplicating ensures that when the same URL exists in
    multiple Brave profiles, the most recent entry is kept.

    Args:
        entries: Combined entries fetched from one or more profiles.
        sort_key: Function extracting the timestamp used for descending sort.

    Returns:
        Deduplicated list of entries ordered newest first.
    """
    sorted_entries = sorted(entries, key=sort_key, reverse=True)
    deduplicated: list[SourceEntry] = []
    seen_urls: set[str] = set()

    for entry in sorted_entries:
        url_key = entry.url.lower()
        if url_key in seen_urls:
            continue
        seen_urls.add(url_key)
        deduplicated.append(entry)

    return deduplicated
