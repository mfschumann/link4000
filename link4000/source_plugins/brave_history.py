r"""Link source plugin for Brave browser history.

Supported platforms:
  - Windows  (%LOCALAPPDATA%\BraveSoftware\Brave-Browser\User Data\<Profile>\History)
  - Linux    (~/.config/BraveSoftware/Brave-Browser/<Profile>/History)
  - macOS    (~/Library/Application Support/BraveSoftware/Brave-Browser/<Profile>/History)
"""

from __future__ import annotations

from pathlib import Path

from link4000.data.loader_types import SourceEntry
from link4000.data.source_registry import SourceRegistry
from link4000.source_plugins._brave_profiles import (
    get_brave_profile_files,
    merge_and_deduplicate_entries,
)
from link4000.source_plugins.edge_history import EdgeHistorySource


@SourceRegistry.register
class BraveHistorySource(EdgeHistorySource):
    """Link source for Brave browsing history across all user profiles."""

    name = "brave_history"
    source_tag = "brave_history"

    @property
    def is_available(self) -> bool:
        """Check if at least one Brave history database is available."""
        return bool(self._get_history_paths())

    def fetch(self) -> list[SourceEntry]:
        """Fetch deduplicated browsing history across all Brave profiles, newest first."""
        entries: list[SourceEntry] = []
        for history_path in self._get_history_paths():
            entries.extend(self._fetch_history_from_path(history_path))
        return merge_and_deduplicate_entries(
            entries,
            sort_key=lambda entry: entry.last_accessed,
        )

    def _get_history_paths(self) -> list[Path]:
        """Return paths to all existing Brave History databases across profiles."""
        return get_brave_profile_files("History")
