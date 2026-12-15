"""Unit tests for the Brave favorites and history source plugins."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import pytest

from link4000.data.source_registry import SourceRegistry
from link4000.source_plugins._brave_profiles import (
    get_brave_profile_files,
    get_brave_user_data_dir,
)
from link4000.source_plugins.brave_favorites import BraveFavoritesSource
from link4000.source_plugins.brave_history import BraveHistorySource


@pytest.fixture(autouse=True)
def _isolate_config(tmp_path):
    """Ensure tests read defaults, not a live ~/.link4000/config.toml."""
    from link4000.utils import config as config_mod

    original_path = config_mod._CONFIG_PATH
    original_cached = config_mod._config
    config_mod._CONFIG_PATH = str(tmp_path / "nonexistent_config.toml")
    config_mod._config = None
    yield
    config_mod._CONFIG_PATH = original_path
    config_mod._config = original_cached


def _write_config(tmp_path: Path, content: str) -> None:
    """Write a temporary config.toml and reset the config cache."""
    from link4000.utils import config as config_mod

    config_file = tmp_path / "config.toml"
    config_file.write_text(content, encoding="utf-8")
    config_mod._CONFIG_PATH = str(config_file)
    config_mod._config = None


def _webkit_micros(days_ago: float) -> int:
    """Return a WebKit timestamp (microseconds since 1601-01-01 UTC) for days_ago."""
    visited = datetime.now(UTC).timestamp() - days_ago * 86400
    return int((visited + 11644473600) * 1_000_000)


def _write_bookmarks(path: Path, children: list[dict]) -> None:
    """Write a minimal Chromium Bookmarks JSON file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "roots": {
            "bookmark_bar": {
                "type": "folder",
                "name": "Bookmarks bar",
                "children": children,
            }
        }
    }
    path.write_text(json.dumps(data), encoding="utf-8")


def _write_history_db(path: Path, rows: list[tuple[str, str, int]]) -> None:
    """Write a minimal Chromium History SQLite database."""
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE urls (url TEXT, title TEXT, last_visit_time INTEGER)")
    conn.executemany(
        "INSERT INTO urls (url, title, last_visit_time) VALUES (?, ?, ?)", rows
    )
    conn.commit()
    conn.close()


def _setup_brave_win32(monkeypatch, tmp_path: Path) -> Path:
    """Point Brave User Data lookup at a temporary Windows LOCALAPPDATA directory."""
    user_data = tmp_path / "BraveSoftware" / "Brave-Browser" / "User Data"
    user_data.mkdir(parents=True)
    monkeypatch.setattr("link4000.source_plugins._brave_profiles.sys.platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    return user_data


class TestBraveProfileDiscovery:
    """Test platform path resolution and multi-profile discovery."""

    def test_win32_user_data_dir_and_profile_order(self, monkeypatch, tmp_path):
        """Finds Default and numbered Profile dirs in deterministic order."""
        user_data = _setup_brave_win32(monkeypatch, tmp_path)
        for profile in (
            "Profile 10",
            "Profile Work",
            "Profile 2",
            "Default",
            "Profile 1",
            "Guest Profile",
        ):
            p = user_data / profile
            p.mkdir()
            (p / "Bookmarks").write_text("{}", encoding="utf-8")

        # Profile directory without the target file is skipped cleanly
        (user_data / "Profile Empty").mkdir()

        assert get_brave_user_data_dir() == user_data
        files = get_brave_profile_files("Bookmarks")
        assert [f.parent.name for f in files] == [
            "Default",
            "Profile 1",
            "Profile 2",
            "Profile 10",
            "Profile Work",
        ]

    def test_linux_and_darwin_paths(self, monkeypatch, tmp_path):
        """Resolves Brave profile paths on Linux and macOS."""
        monkeypatch.setattr(Path, "home", lambda: tmp_path)

        linux_profile = tmp_path / ".config" / "BraveSoftware" / "Brave-Browser" / "Default"
        linux_profile.mkdir(parents=True)
        (linux_profile / "History").write_text("", encoding="utf-8")
        monkeypatch.setattr("link4000.source_plugins._brave_profiles.sys.platform", "linux")
        assert get_brave_profile_files("History") == [linux_profile / "History"]

        mac_profile = (
            tmp_path
            / "Library"
            / "Application Support"
            / "BraveSoftware"
            / "Brave-Browser"
            / "Profile 1"
        )
        mac_profile.mkdir(parents=True)
        (mac_profile / "Bookmarks").write_text("{}", encoding="utf-8")
        monkeypatch.setattr("link4000.source_plugins._brave_profiles.sys.platform", "darwin")
        assert get_brave_profile_files("Bookmarks") == [mac_profile / "Bookmarks"]

    def test_missing_localappdata_returns_none(self, monkeypatch):
        """Missing LOCALAPPDATA on Windows returns None cleanly."""
        monkeypatch.setattr("link4000.source_plugins._brave_profiles.sys.platform", "win32")
        monkeypatch.delenv("LOCALAPPDATA", raising=False)
        assert get_brave_user_data_dir() is None
        assert get_brave_profile_files("Bookmarks") == []

    def test_unsupported_platform_returns_none(self, monkeypatch):
        """Unsupported platforms return None cleanly."""
        monkeypatch.setattr("link4000.source_plugins._brave_profiles.sys.platform", "freebsd")
        assert get_brave_user_data_dir() is None
        assert get_brave_profile_files("Bookmarks") == []


class TestBraveFavoritesSource:
    """Test multi-profile Brave favorites fetching and deduplication."""

    def test_registered_with_expected_metadata(self):
        """BraveFavoritesSource registers under brave_favorites."""
        SourceRegistry._ensure_plugins_loaded()
        registered = SourceRegistry.get_registered_sources()
        assert registered.get("brave_favorites") is BraveFavoritesSource

        source = BraveFavoritesSource()
        assert source.name == "brave_favorites"
        assert source.source_tag == "brave_favorites"

    def test_is_available_reflects_bookmarks_presence(self, monkeypatch, tmp_path):
        """is_available is False without Bookmarks and True when at least one exists."""
        user_data = _setup_brave_win32(monkeypatch, tmp_path)
        source = BraveFavoritesSource()
        assert source.is_available is False

        _write_bookmarks(user_data / "Profile 1" / "Bookmarks", [])
        assert source.is_available is True

    def test_fetch_merges_two_profiles_and_deduplicates_newest(self, monkeypatch, tmp_path):
        """Combines two profiles, keeps folder tags, and deduplicates by URL."""
        user_data = _setup_brave_win32(monkeypatch, tmp_path)

        _write_bookmarks(
            user_data / "Default" / "Bookmarks",
            [
                {
                    "type": "folder",
                    "name": "Work",
                    "children": [
                        {
                            "type": "url",
                            "name": "Shared Old",
                            "url": "https://Shared.Example/docs",
                            "date_added": _webkit_micros(10),
                        },
                        {
                            "type": "url",
                            "name": "Default Only",
                            "url": "https://default.example",
                            "date_added": _webkit_micros(5),
                        },
                    ],
                }
            ],
        )
        _write_bookmarks(
            user_data / "Profile 1" / "Bookmarks",
            [
                {
                    "type": "folder",
                    "name": "Projects",
                    "children": [
                        {
                            "type": "url",
                            "name": "Shared New",
                            "url": "https://shared.example/docs",
                            "date_added": _webkit_micros(1),
                        },
                        {
                            "type": "url",
                            "name": "Profile 1 Only",
                            "url": "https://profile1.example",
                            "date_added": _webkit_micros(2),
                        },
                    ],
                }
            ],
        )

        entries = BraveFavoritesSource().fetch()
        assert [e.url for e in entries] == [
            "https://shared.example/docs",
            "https://profile1.example",
            "https://default.example",
        ]
        assert entries[0].title == "Shared New"
        assert entries[0].source_tag == "brave_favorites"
        assert entries[0].extra_tags == ["Projects"]
        assert entries[2].extra_tags == ["Work"]

    def test_respects_brave_favorites_config(self, monkeypatch, tmp_path):
        """Folder tag options are read from [sources.brave_favorites]."""
        user_data = _setup_brave_win32(monkeypatch, tmp_path)
        _write_config(
            tmp_path,
            """
[sources.brave_favorites]
folder_tags_enabled = false
""",
        )
        _write_bookmarks(
            user_data / "Profile 1" / "Bookmarks",
            [
                {
                    "type": "folder",
                    "name": "Work",
                    "children": [
                        {
                            "type": "url",
                            "name": "Doc",
                            "url": "https://work.example",
                            "date_added": _webkit_micros(1),
                        }
                    ],
                }
            ],
        )

        entries = BraveFavoritesSource().fetch()
        assert len(entries) == 1
        assert entries[0].extra_tags == []


class TestBraveHistorySource:
    """Test multi-profile Brave history fetching and deduplication."""

    def test_registered_with_expected_metadata(self):
        """BraveHistorySource registers under brave_history."""
        SourceRegistry._ensure_plugins_loaded()
        registered = SourceRegistry.get_registered_sources()
        assert registered.get("brave_history") is BraveHistorySource

        source = BraveHistorySource()
        assert source.name == "brave_history"
        assert source.source_tag == "brave_history"

    def test_is_available_reflects_history_presence(self, monkeypatch, tmp_path):
        """is_available is False without History DBs and True when one exists."""
        user_data = _setup_brave_win32(monkeypatch, tmp_path)
        source = BraveHistorySource()
        assert source.is_available is False

        _write_history_db(user_data / "Default" / "History", [])
        assert source.is_available is True

    def test_fetch_merges_two_profiles_and_deduplicates_newest(self, monkeypatch, tmp_path):
        """Combines two profiles, filters by max_age_days, and keeps newest visit."""
        user_data = _setup_brave_win32(monkeypatch, tmp_path)
        _write_config(
            tmp_path,
            """
[sources.brave_history]
max_age_days = 30
""",
        )

        _write_history_db(
            user_data / "Default" / "History",
            [
                ("https://Shared.Example/page", "Old Visit", _webkit_micros(10)),
                ("https://default.example", "Default Visit", _webkit_micros(3)),
                ("https://expired.example", "Expired Visit", _webkit_micros(60)),
            ],
        )
        _write_history_db(
            user_data / "Profile 1" / "History",
            [
                ("https://shared.example/page", "New Visit", _webkit_micros(1)),
                ("https://profile1.example", "Profile 1 Visit", _webkit_micros(2)),
            ],
        )

        entries = BraveHistorySource().fetch()
        assert [e.url for e in entries] == [
            "https://shared.example/page",
            "https://profile1.example",
            "https://default.example",
        ]
        assert entries[0].title == "New Visit"
        assert all(e.source_tag == "brave_history" for e in entries)
