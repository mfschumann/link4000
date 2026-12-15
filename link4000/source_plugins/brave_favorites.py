r"""Link source plugin for Brave browser favorites.

Supported platforms:
  - Windows  (%LOCALAPPDATA%\BraveSoftware\Brave-Browser\User Data\<Profile>\Bookmarks)
  - Linux    (~/.config/BraveSoftware/Brave-Browser/<Profile>/Bookmarks)
  - macOS    (~/Library/Application Support/BraveSoftware/Brave-Browser/<Profile>/Bookmarks)
"""

from __future__ import annotations

from pathlib import Path

from link4000.data.loader_types import SourceEntry
from link4000.data.source_registry import SourceRegistry
from link4000.source_plugins._brave_profiles import (
    get_brave_profile_files,
    merge_and_deduplicate_entries,
)
from link4000.source_plugins.edge_favorites import EdgeFavoritesSource


@SourceRegistry.register
class BraveFavoritesSource(EdgeFavoritesSource):
    """Link source for Brave browser favorites across all user profiles."""

    name = "brave_favorites"
    source_tag = "brave_favorites"

    @property
    def is_available(self) -> bool:
        """Check if at least one Brave favorites file is available."""
        return bool(self._get_bookmarks_paths())

    def fetch(self) -> list[SourceEntry]:
        """Return deduplicated favorites from all Brave profiles, newest first."""
        entries: list[SourceEntry] = []
        for bookmarks_path in self._get_bookmarks_paths():
            entries.extend(self._fetch_favorites_from_path(bookmarks_path))
        return merge_and_deduplicate_entries(
            entries,
            sort_key=lambda entry: entry.created_at,
        )

    def _get_bookmarks_paths(self) -> list[Path]:
        """Return paths to all existing Brave Bookmarks files across profiles."""
        return get_brave_profile_files("Bookmarks")
