"""Unit tests for configuration management."""

import os

import pytest

from link4000.utils import config

# Skip all tests if PySide6 is not available
try:
    from PySide6.QtGui import QColor  # noqa: F401

    _has_pyside6 = True
except ImportError:
    _has_pyside6 = False

pytestmark = pytest.mark.skipif(not _has_pyside6, reason="PySide6 not available")


class TestConfigDefaults:
    """Test default configuration values."""

    @pytest.fixture(autouse=True)
    def _isolate_from_live_config(self, tmp_path):
        """Ensure tests read defaults, not a live ~/.link4000/config.toml."""
        original_path = config._CONFIG_PATH
        original_cached = config._config
        config._CONFIG_PATH = str(tmp_path / "nonexistent_config.toml")
        config._config = None
        yield
        config._CONFIG_PATH = original_path
        config._config = original_cached

    def test_default_colors(self):
        """Test default color values."""
        from PySide6.QtGui import QColor

        # These should not raise exceptions
        color = config.get_color_for_link("https://example.com", "web", "")
        assert isinstance(color, QColor)

        color = config.get_color_for_link("/path/to/folder", "folder", "")
        assert isinstance(color, QColor)

        color = config.get_color_for_link("/path/to/file.txt", "file", ".txt")
        assert isinstance(color, QColor)

    def test_default_sharepoint_patterns(self):
        """Test default SharePoint patterns."""
        patterns = config.get_sharepoint_patterns()
        assert isinstance(patterns, list)
        assert len(patterns) > 0

    def test_default_links_file_path(self):
        """Test default links file path."""
        path = config.get_links_file_path()
        assert path.endswith("links.json")
        assert ".link4000" in path

    def test_default_theme(self):
        """Test default theme value."""
        theme = config.get_theme()
        assert theme in ["light", "dark"]

    def test_default_tray_behavior(self):
        """Test default tray behavior value."""
        behavior = config.get_tray_behavior()
        assert behavior == "close_to_tray"

    def test_default_reload_interval_minutes(self):
        """Test default reload_interval_minutes value."""
        from link4000.utils.config import get_reload_interval_minutes

        interval = get_reload_interval_minutes()
        assert interval == 15

    def test_default_enabled_sources(self):
        """Test default enabled sources list contains expected values."""
        sources = config.get_enabled_sources()
        assert isinstance(sources, list)
        assert "recent_windows" in sources
        assert "recent_linux_gnome" in sources
        assert "office_recent" in sources
        assert "edge_favorites" in sources
        assert "edge_history" in sources
        assert "brave_favorites" in sources
        assert "brave_history" in sources

    def test_default_exclusion_patterns(self):
        """Test default exclusion_patterns is an empty list."""
        patterns = config.get_exclusion_patterns()
        assert isinstance(patterns, list)
        assert patterns == []

    def test_edge_favorites_source_defaults(self):
        """Test that edge_favorites source defaults include folder tag options."""
        source_cfg = config.get_source_config("edge_favorites")
        assert source_cfg["enabled"] is True
        assert source_cfg["folder_tags_enabled"] is True
        assert source_cfg["folder_name_exclusion_patterns"] == []

    def test_brave_source_defaults(self):
        """Test that brave_favorites and brave_history defaults match expectations."""
        fav_cfg = config.get_source_config("brave_favorites")
        assert fav_cfg["enabled"] is True
        assert fav_cfg["folder_tags_enabled"] is True
        assert fav_cfg["folder_name_exclusion_patterns"] == []

        hist_cfg = config.get_source_config("brave_history")
        assert hist_cfg["enabled"] is True
        assert hist_cfg["max_age_days"] == 30

    def test_detect_system_theme_returns_light_or_dark(self):
        """Test that detect_system_theme returns 'light' or 'dark'."""
        theme = config.detect_system_theme()
        assert theme in ["light", "dark"]

    def test_detect_system_theme_with_mock_dark(self, monkeypatch):
        """Test detect_system_theme returns 'dark' when OS is in dark mode."""
        from unittest.mock import MagicMock

        from PySide6.QtGui import QGuiApplication, Qt

        mock_hints = MagicMock()
        mock_hints.colorScheme.return_value = Qt.ColorScheme.Dark
        mock_app = MagicMock()
        mock_app.styleHints.return_value = mock_hints
        monkeypatch.setattr(QGuiApplication, "instance", lambda: mock_app)

        theme = config.detect_system_theme()
        assert theme == "dark"

    def test_detect_system_theme_with_mock_light(self, monkeypatch):
        """Test detect_system_theme returns 'light' when OS is in light mode."""
        from unittest.mock import MagicMock

        from PySide6.QtGui import QGuiApplication, Qt

        mock_hints = MagicMock()
        mock_hints.colorScheme.return_value = Qt.ColorScheme.Light
        mock_app = MagicMock()
        mock_app.styleHints.return_value = mock_hints
        monkeypatch.setattr(QGuiApplication, "instance", lambda: mock_app)

        theme = config.detect_system_theme()
        assert theme == "light"


class TestConfigWithFile:
    """Test configuration with custom config file."""

    @pytest.fixture
    def temp_config(self, tmp_path):
        """Create a temporary config file."""
        config_dir = tmp_path / ".link4000"
        config_dir.mkdir()

        # Temporarily override config path
        original_path = config._CONFIG_PATH
        config_file = config_dir / "config.toml"
        config._CONFIG_PATH = str(config_file)
        config._config = None  # Reset cached config

        yield str(config_file)

        # Restore original
        config._CONFIG_PATH = original_path
        config._config = None

    def test_custom_links_file(self, temp_config):
        """Test loading custom links file path."""
        with open(temp_config, "w") as f:
            f.write("""
[global]
links_file = "/custom/path/links.json"
""")

        path = config.get_links_file_path()
        assert path == "/custom/path/links.json"

    def test_custom_tray_behavior_close_to_tray(self, temp_config):
        """Test loading close_to_tray tray behavior."""
        with open(temp_config, "w") as f:
            f.write("""
[global]
tray_behavior = "close_to_tray"
""")

        behavior = config.get_tray_behavior()
        assert behavior == "close_to_tray"

    def test_custom_tray_behavior_minimize_to_tray(self, temp_config):
        """Test loading minimize_to_tray tray behavior."""
        with open(temp_config, "w") as f:
            f.write("""
[global]
tray_behavior = "minimize_to_tray"
""")

        behavior = config.get_tray_behavior()
        assert behavior == "minimize_to_tray"

    def test_custom_tray_behavior_normal(self, temp_config):
        """Test loading normal tray behavior."""
        with open(temp_config, "w") as f:
            f.write("""
[global]
tray_behavior = "normal"
""")

        behavior = config.get_tray_behavior()
        assert behavior == "normal"

    def test_invalid_tray_behavior_falls_back_to_default(self, temp_config):
        """Test that invalid tray behavior falls back to default."""
        with open(temp_config, "w") as f:
            f.write("""
[global]
tray_behavior = "invalid_value"
""")

        behavior = config.get_tray_behavior()
        assert behavior == "close_to_tray"

    def test_custom_enabled_sources(self, temp_config):
        """Test disabling a source via per-source enabled option."""
        with open(temp_config, "w") as f:
            f.write("""
[sources.recent_windows]
enabled = false
""")

        sources = config.get_enabled_sources()
        assert "recent_windows" not in sources
        assert "recent_linux_gnome" in sources  # still enabled by default

    def test_edge_favorites_folder_tags_config(self, temp_config):
        """Test loading folder tag options for edge_favorites from config."""
        with open(temp_config, "w") as f:
            f.write("""
[sources.edge_favorites]
folder_tags_enabled = false
folder_name_exclusion_patterns = ["^/Favoritenleiste/"]
""")

        source_cfg = config.get_source_config("edge_favorites")
        assert source_cfg["enabled"] is True  # default preserved
        assert source_cfg["folder_tags_enabled"] is False
        assert source_cfg["folder_name_exclusion_patterns"] == ["^/Favoritenleiste/"]

    def test_custom_colors(self, temp_config):
        """Test loading custom colors."""
        with open(temp_config, "w") as f:
            f.write("""
[colors]
web = "#FF0000"
folder = "#00FF00"
""")

        color = config.get_color_for_link("https://example.com", "web", "")
        assert color.name() == "#ff0000"

    def test_extension_colors(self, temp_config):
        """Test custom extension colors."""
        with open(temp_config, "w") as f:
            f.write("""
[extensions]
".pdf" = "#FF5500"
".docx" = "#0055FF"
""")

        color = config.get_color_for_link("file.pdf", "file", ".pdf")
        assert color.name() == "#ff5500"

    def test_custom_reload_interval_minutes(self, temp_config):
        """Test loading custom reload_interval_minutes."""
        with open(temp_config, "w") as f:
            f.write("""
[global]
reload_interval_minutes = 30
""")
        from link4000.utils.config import get_reload_interval_minutes

        interval = get_reload_interval_minutes()
        assert interval == 30

    def test_negative_reload_interval_clamped_to_zero(self, temp_config):
        """Test that negative reload_interval_minutes is clamped to zero."""
        with open(temp_config, "w") as f:
            f.write("""
[global]
reload_interval_minutes = -5
""")
        from link4000.utils.config import get_reload_interval_minutes

        interval = get_reload_interval_minutes()
        assert interval == 0

    def test_invalid_reload_interval_fallback_to_default(self, temp_config):
        """Test that non-integer reload_interval_minutes falls back to default."""
        with open(temp_config, "w") as f:
            f.write("""
[global]
reload_interval_minutes = "invalid"
""")
        from link4000.utils.config import get_reload_interval_minutes

        interval = get_reload_interval_minutes()
        assert interval == 15  # default

    def test_dark_colors_used_when_theme_dark(self, temp_config, monkeypatch):
        """Test that colors_dark section is used when system theme is 'dark'."""
        monkeypatch.setattr(config, "detect_system_theme", lambda: "dark")

        color = config.get_color_for_link("https://example.com", "web", "")
        assert color.name() == "#4da6ff"

        color = config.get_color_for_link("/path/to/folder", "folder", "")
        assert color.name() == "#ffb340"

    def test_custom_colors_dark(self, temp_config, monkeypatch):
        """Test loading custom dark colors."""
        monkeypatch.setattr(config, "detect_system_theme", lambda: "dark")
        with open(temp_config, "w") as f:
            f.write("""
[colors_dark]
web = "#FF0000"
folder = "#00FF00"
""")

        color = config.get_color_for_link("https://example.com", "web", "")
        assert color.name() == "#ff0000"

    def test_extensions_dark(self, temp_config, monkeypatch):
        """Test custom dark extension colors."""
        monkeypatch.setattr(config, "detect_system_theme", lambda: "dark")
        with open(temp_config, "w") as f:
            f.write("""
[extensions_dark]
".pdf" = "#FF5500"
""")

        color = config.get_color_for_link("file.pdf", "file", ".pdf")
        assert color.name() == "#ff5500"

    def test_light_colors_used_when_theme_light(self, temp_config, monkeypatch):
        """Test that colors section is used when system theme is 'light'."""
        monkeypatch.setattr(config, "detect_system_theme", lambda: "light")

        color = config.get_color_for_link("https://example.com", "web", "")
        assert color.name() == "#0066cc"


class TestSetConfigPath:
    """Test set_config_path() overrides the config file location."""

    @pytest.fixture(autouse=True)
    def _restore_after(self):
        """Save and restore module-level config state after each test."""
        original_path = config._CONFIG_PATH
        original_default = config._DEFAULT_CONFIG_PATH
        original_cached = config._config
        yield
        config._CONFIG_PATH = original_path
        config._DEFAULT_CONFIG_PATH = original_default
        config._config = original_cached

    def test_sets_config_path(self, tmp_path):
        """set_config_path updates _CONFIG_PATH."""
        target = tmp_path / "custom.toml"
        target.write_text('[global]\ntray_behavior = "normal"\n')
        config.set_config_path(str(target))
        assert config._CONFIG_PATH == str(target)

    def test_resets_cached_config(self):
        """set_config_path clears the cached config so it reloads."""
        config._config = {"colors": {"web": "#AAAAAA"}}
        config.set_config_path("/nonexistent/path.toml")
        assert config._config is None

    def test_expands_tilde(self):
        """set_config_path expands ~ to the home directory."""
        config.set_config_path("~/myconfig.toml")
        assert config._CONFIG_PATH.endswith("/myconfig.toml")
        assert "~" not in config._CONFIG_PATH

    def test_loads_from_overridden_path(self, tmp_path):
        """Config values come from the path set via set_config_path."""
        target = tmp_path / "alt.toml"
        target.write_text('[global]\ntray_behavior = "normal"\n')
        config.set_config_path(str(target))
        assert config.get_tray_behavior() == "normal"

    def test_ensure_config_uses_overridden_path(self, tmp_path):
        """ensure_config_exists creates the file at the overridden path."""
        target = tmp_path / "new.toml"
        assert not target.exists()
        config.set_config_path(str(target))
        config.ensure_config_exists()
        assert target.exists()
        assert "[global]" in target.read_text()


class TestEnsureConfigExists:
    """Test config file creation."""

    def test_creates_config_if_missing(self, tmp_path, monkeypatch):
        """Test that config file is created if missing."""
        import tomllib

        config_dir = tmp_path / ".link4000"
        config_file = config_dir / "config.toml"

        monkeypatch.setattr(config, "_CONFIG_PATH", str(config_file))
        config._config = None

        config.ensure_config_exists()

        assert config_file.exists()

        content = config_file.read_text()
        assert "[global]" in content
        assert "[sources.recent_windows]" in content
        assert "[colors]" in content
        assert "[colors_dark]" in content
        assert "tray_behavior" in content
        assert "enabled =" in content

        # The generated config references the hosted JSON schema so editors
        # (Taplo / Even Better TOML) can offer autocompletion and tooltips.
        assert "#:schema https://mfs.name/link4000/config.schema.json" in content

        # The schema directive is a comment and must not break TOML parsing.
        with open(config_file, "rb") as f:
            parsed = tomllib.load(f)
        assert isinstance(parsed, dict)


class TestGetAzureCliPath:
    """Test get_azure_cli_path function."""

    @pytest.fixture
    def temp_config(self, tmp_path):
        """Create a temporary config file."""
        config_dir = tmp_path / ".link4000"
        config_dir.mkdir()

        original_path = config._CONFIG_PATH
        config_file = config_dir / "config.toml"
        config._CONFIG_PATH = str(config_file)
        config._config = None

        yield str(config_file)

        config._CONFIG_PATH = original_path
        config._config = None

    def test_default_azure_cli_path(self, temp_config):
        """Test that default azure_cli_path is 'az'."""
        with open(temp_config, "w") as f:
            f.write("")
        path = config.get_azure_cli_path()
        assert path == "az"

    def test_custom_azure_cli_path(self, temp_config):
        """Test custom azure_cli_path configuration."""
        with open(temp_config, "w") as f:
            f.write("""
[onedrive]
azure_cli_path = "C:/Program Files/Azure/az.exe"
""")
        path = config.get_azure_cli_path()
        assert path == "C:/Program Files/Azure/az.exe"

    def test_custom_azure_cli_path_unix(self, temp_config):
        """Test custom azure_cli_path with unix path."""
        with open(temp_config, "w") as f:
            f.write("""
[onedrive]
azure_cli_path = "/usr/local/bin/az"
""")
        path = config.get_azure_cli_path()
        assert path == "/usr/local/bin/az"


class TestGetFullConfig:
    """Test get_full_config function."""

    @pytest.fixture
    def temp_config(self, tmp_path):
        """Create a temporary config file."""
        config_dir = tmp_path / ".link4000"
        config_dir.mkdir()

        original_path = config._CONFIG_PATH
        config_file = config_dir / "config.toml"
        config._CONFIG_PATH = str(config_file)
        config._config = None

        yield str(config_file)

        config._CONFIG_PATH = original_path
        config._config = None

    def test_full_config_returns_defaults(self, temp_config):
        """Test that get_full_config returns defaults when no user config."""
        with open(temp_config, "w") as f:
            f.write("")
        full_cfg = config.get_full_config()
        assert full_cfg["global"]["tray_behavior"] == "close_to_tray"
        assert full_cfg["colors"]["web"] == "#0066CC"
        assert full_cfg["colors_dark"]["web"] == "#4DA6FF"

    def test_full_config_merges_user_config(self, temp_config):
        """Test that user config overrides defaults."""
        with open(temp_config, "w") as f:
            f.write("""
[global]
tray_behavior = "minimize_to_tray"

[colors]
web = "#FF0000"
""")
        full_cfg = config.get_full_config()
        assert (
            full_cfg["global"]["tray_behavior"] == "minimize_to_tray"
        )  # user override
        assert full_cfg["colors"]["web"] == "#FF0000"  # user override
        assert full_cfg["colors"]["folder"] == "#FF9500"  # default preserved

    def test_full_config_includes_all_sources(self, temp_config):
        """Test that all source plugins are included."""
        with open(temp_config, "w") as f:
            f.write("")
        full_cfg = config.get_full_config()
        assert "recent_windows" in full_cfg["sources"]
        assert "recent_linux_gnome" in full_cfg["sources"]
        assert "office_recent" in full_cfg["sources"]
        assert "edge_favorites" in full_cfg["sources"]
        assert "edge_history" in full_cfg["sources"]
        assert "brave_favorites" in full_cfg["sources"]
        assert "brave_history" in full_cfg["sources"]

    def test_full_config_user_source_config(self, temp_config):
        """Test that user source config overrides defaults."""
        with open(temp_config, "w") as f:
            f.write("""
[sources.recent_windows]
enabled = false
max_age_days = 7
""")
        full_cfg = config.get_full_config()
        assert full_cfg["sources"]["recent_windows"]["enabled"] is False
        assert full_cfg["sources"]["recent_windows"]["max_age_days"] == 7
        # Other sources should have defaults


class TestShowTagsColumn:
    """Test get_show_tags_column function (defaults)."""

    @pytest.fixture(autouse=True)
    def _isolate_from_live_config(self, tmp_path):
        """Ensure tests read defaults, not a live ~/.link4000/config.toml."""
        original_path = config._CONFIG_PATH
        original_cached = config._config
        config._CONFIG_PATH = str(tmp_path / "nonexistent_config.toml")
        config._config = None
        yield
        config._CONFIG_PATH = original_path
        config._config = original_cached

    def test_default_show_tags_column(self):
        """Test that show_tags_column defaults to True."""
        assert config.get_show_tags_column() is True


class TestShowTagsColumnWithFile:
    """Test show_tags_column with custom config file."""

    @pytest.fixture
    def temp_config(self, tmp_path):
        """Create a temporary config file."""
        config_dir = tmp_path / ".link4000"
        config_dir.mkdir()

        original_path = config._CONFIG_PATH
        config_file = config_dir / "config.toml"
        config._CONFIG_PATH = str(config_file)
        config._config = None

        yield str(config_file)

        config._CONFIG_PATH = original_path
        config._config = None

    def test_disabled_show_tags_column(self, temp_config):
        """Test that show_tags_column = false is loaded."""
        with open(temp_config, "w") as f:
            f.write("""
[global]
show_tags_column = false
""")

        assert config.get_show_tags_column() is False

    def test_invalid_show_tags_column_falls_back_to_default(self, temp_config):
        """Test that a non-boolean show_tags_column falls back to True."""
        with open(temp_config, "w") as f:
            f.write("""
[global]
show_tags_column = "no"
""")

        assert config.get_show_tags_column() is True


class TestExtensionGroups:
    """Test get_extension_groups function."""

    @pytest.fixture
    def temp_config(self, tmp_path):
        """Create a temporary config file."""
        config_dir = tmp_path / ".link4000"
        config_dir.mkdir()

        original_path = config._CONFIG_PATH
        config_file = config_dir / "config.toml"
        config._CONFIG_PATH = str(config_file)
        config._config = None

        yield str(config_file)

        config._CONFIG_PATH = original_path
        config._config = None

    def test_no_groups_by_default(self, temp_config):
        """Test that an empty config yields no extension groups."""
        with open(temp_config, "w") as f:
            f.write("")

        assert config.get_extension_groups() == []

    def test_parses_and_normalizes_groups(self, temp_config):
        """Test that groups are parsed and extensions are normalized."""
        with open(temp_config, "w") as f:
            f.write("""
[[extension_groups]]
name = "Pictures"
color = "#FF9800"
color_dark = "#FFFFFF"
extensions = [".png", ".JPG", "jpeg"]

[[extension_groups]]
name = "Office documents"
color = "#1E88E5"
extensions = [".doc", ".docx"]
""")

        groups = config.get_extension_groups()
        assert len(groups) == 2
        assert groups[0]["name"] == "Pictures"
        assert groups[0]["color"] == "#FF9800"
        assert groups[0]["color_dark"] == "#FFFFFF"
        assert groups[0]["extensions"] == [".png", ".jpg", ".jpeg"]
        assert groups[1]["name"] == "Office documents"

    def test_invalid_groups_skipped(self, temp_config):
        """Test that invalid or incomplete group definitions are skipped."""
        with open(temp_config, "w") as f:
            f.write("""
[[extension_groups]]
name = ""
color = "#FF9800"
extensions = [".png"]

[[extension_groups]]
color = "#FF9800"
extensions = [".jpg"]

[[extension_groups]]
name = "NoColor"
extensions = [".jpg"]

[[extension_groups]]
name = "BadExts"
color = "#FF9800"
extensions = [".png", 42]

[[extension_groups]]
name = "NoExts"
color = "#FF9800"

[[extension_groups]]
name = "EmptyExts"
color = "#FF9800"
extensions = ["   "]
""")

        assert config.get_extension_groups() == []

    def test_non_list_groups_ignored(self, temp_config):
        """Test that a non-list extension_groups value is ignored."""
        with open(temp_config, "w") as f:
            f.write('extension_groups = "invalid"\n')

        assert config.get_extension_groups() == []

    def test_duplicate_extension_first_group_wins(self, temp_config):
        """Test that an extension claimed by an earlier group stays there."""
        with open(temp_config, "w") as f:
            f.write("""
[[extension_groups]]
name = "First"
color = "#111111"
extensions = [".png", ".jpg"]

[[extension_groups]]
name = "Second"
color = "#333333"
extensions = [".jpg", ".gif"]
""")

        groups = config.get_extension_groups()
        assert len(groups) == 2
        assert groups[0]["extensions"] == [".png", ".jpg"]
        assert groups[1]["extensions"] == [".gif"]

    def test_duplicate_group_name_skipped(self, temp_config):
        """Test that a later group with an already-used name is skipped."""
        with open(temp_config, "w") as f:
            f.write("""
[[extension_groups]]
name = "Pictures"
color = "#111111"
extensions = [".png"]

[[extension_groups]]
name = "Pictures"
color = "#222222"
extensions = [".bmp"]
""")

        groups = config.get_extension_groups()
        assert len(groups) == 1
        assert groups[0]["extensions"] == [".png"]

    def test_color_dark_falls_back_to_color(self, temp_config):
        """Test that a missing color_dark falls back to color."""
        with open(temp_config, "w") as f:
            f.write("""
[[extension_groups]]
name = "Pictures"
color = "#FF9800"
extensions = [".png"]
""")

        groups = config.get_extension_groups()
        assert groups[0]["color_dark"] == "#FF9800"


class TestExtensionGroupColors:
    """Test color resolution with extension groups."""

    @pytest.fixture
    def temp_config(self, tmp_path):
        """Create a temporary config file."""
        config_dir = tmp_path / ".link4000"
        config_dir.mkdir()

        original_path = config._CONFIG_PATH
        config_file = config_dir / "config.toml"
        config._CONFIG_PATH = str(config_file)
        config._config = None

        yield str(config_file)

        config._CONFIG_PATH = original_path
        config._config = None

    def _write_groups_config(self, temp_config, extra: str = "") -> None:
        """Write a config file with two extension groups plus extra content."""
        with open(temp_config, "w") as f:
            f.write(
                """
[[extension_groups]]
name = "Pictures"
color = "#FF9800"
color_dark = "#FFFFFF"
extensions = [".png", ".jpg"]

[[extension_groups]]
name = "Office documents"
color = "#1E88E5"
extensions = [".doc", ".docx"]
"""
                + extra
            )

    def test_group_color_used_in_light_theme(self, temp_config, monkeypatch):
        """Test that the group color is used for a grouped extension."""
        monkeypatch.setattr(config, "detect_system_theme", lambda: "light")
        self._write_groups_config(temp_config)

        color = config.get_color_for_link("file.png", "file", ".png")
        assert color.name() == "#ff9800"

    def test_group_dark_color_used_in_dark_theme(self, temp_config, monkeypatch):
        """Test that color_dark is used for a grouped extension in dark mode."""
        monkeypatch.setattr(config, "detect_system_theme", lambda: "dark")
        self._write_groups_config(temp_config)

        color = config.get_color_for_link("file.png", "file", ".png")
        assert color.name() == "#ffffff"

    def test_color_dark_falls_back_to_color_in_dark_theme(
        self, temp_config, monkeypatch
    ):
        """Test that a group without color_dark uses color in dark mode."""
        monkeypatch.setattr(config, "detect_system_theme", lambda: "dark")
        self._write_groups_config(temp_config)

        color = config.get_color_for_link("file.doc", "file", ".doc")
        assert color.name() == "#1e88e5"

    def test_explicit_extension_color_overrides_group(self, temp_config, monkeypatch):
        """Test that [extensions] takes precedence over the group color."""
        monkeypatch.setattr(config, "detect_system_theme", lambda: "light")
        self._write_groups_config(
            temp_config, extra='\n[extensions]\n".png" = "#123456"\n'
        )

        color = config.get_color_for_link("file.png", "file", ".png")
        assert color.name() == "#123456"

    def test_explicit_dark_extension_color_overrides_group(
        self, temp_config, monkeypatch
    ):
        """Test that [extensions_dark] takes precedence over color_dark."""
        monkeypatch.setattr(config, "detect_system_theme", lambda: "dark")
        self._write_groups_config(
            temp_config, extra='\n[extensions_dark]\n".png" = "#654321"\n'
        )

        color = config.get_color_for_link("file.png", "file", ".png")
        assert color.name() == "#654321"

    def test_builtin_default_extension_color_still_applies(
        self, temp_config, monkeypatch
    ):
        """Test that extensions outside groups keep their built-in default."""
        monkeypatch.setattr(config, "detect_system_theme", lambda: "light")
        self._write_groups_config(temp_config)

        color = config.get_color_for_link("file.pdf", "file", ".pdf")
        assert color.name() == "#e53935"

    def test_ungrouped_unknown_extension_falls_back_to_file_color(
        self, temp_config, monkeypatch
    ):
        """Test that extensions without any configuration use colors.file."""
        monkeypatch.setattr(config, "detect_system_theme", lambda: "light")
        self._write_groups_config(temp_config)

        color = config.get_color_for_link("file.xyz", "file", ".xyz")
        assert color.name() == "#333333"


class TestConfigSchema:
    """Test the JSON schema shipped for config.toml editor support."""

    _EXPECTED_URL = "https://mfs.name/link4000/config.schema.json"
    _EXPECTED_TOP_LEVEL_PROPERTIES = frozenset(
        {
            "global",
            "sources",
            "colors",
            "colors_dark",
            "extensions",
            "extensions_dark",
            "extension_groups",
            "onedrive",
        }
    )

    @staticmethod
    def _load_schema() -> dict:
        """Load and parse the shipped config.schema.json.

        Returns:
            The parsed JSON schema as a dict.
        """
        import json

        # tests/ -> repo root -> config.schema.json
        schema_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "config.schema.json",
        )
        with open(schema_path, encoding="utf-8") as f:
            return json.load(f)

    def test_schema_is_valid_json(self):
        """Test that config.schema.json parses as JSON."""
        schema = self._load_schema()
        assert isinstance(schema, dict)

    def test_schema_id_matches_hosted_url(self):
        """Test that the schema $id points at the hosted URL."""
        schema = self._load_schema()
        assert schema["$id"] == self._EXPECTED_URL

    def test_schema_covers_top_level_sections(self):
        """Test that the schema documents all known top-level config sections."""
        schema = self._load_schema()
        properties = schema.get("properties", {})
        missing = self._EXPECTED_TOP_LEVEL_PROPERTIES - set(properties)
        assert not missing, f"Schema is missing sections: {sorted(missing)}"

    def test_schema_global_defaults_match_code(self):
        """Test that schema defaults for [global] match the code defaults."""
        schema = self._load_schema()
        global_props = schema["properties"]["global"]["properties"]
        defaults = config._DEFAULTS["global"]
        assert global_props["tray_behavior"]["default"] == defaults["tray_behavior"]
        assert (
            global_props["reload_interval_minutes"]["default"]
            == defaults["reload_interval_minutes"]
        )
        assert (
            global_props["show_tags_column"]["default"]
            == defaults["show_tags_column"]
        )

    def test_schema_colors_match_code(self):
        """Test that schema default colors match the code defaults."""
        schema = self._load_schema()
        for section in ("colors", "colors_dark"):
            props = schema["properties"][section]["properties"]
            defaults = config._DEFAULTS[section]
            for key, value in defaults.items():
                assert props[key]["default"] == value

    def test_schema_sources_match_code(self):
        """Test that schema source entries cover all default sources and match defaults."""
        schema = self._load_schema()
        source_props = schema["properties"]["sources"]["properties"]
        for source_name, defaults in config._DEFAULTS["sources"].items():
            assert source_name in source_props
            props = source_props[source_name]["properties"]
            for key, value in defaults.items():
                assert props[key]["default"] == value
