"""Configuration loading and link color resolution for Link4000."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PySide6.QtGui import QColor

_DEFAULT_CONFIG_PATH = os.path.join(os.path.expanduser("~/.link4000"), "config.toml")
_CONFIG_PATH = _DEFAULT_CONFIG_PATH

#: URL of the hosted JSON schema for config.toml editor support.
CONFIG_SCHEMA_URL: str = "https://mfs.name/link4000/config.schema.json"

_DEFAULTS = {
    "global": {
        "links_file": "",
        "sharepoint_patterns": [
            r"sharepoint\.com/.*",
            r"onedrive\.live\.com/.*",
        ],
        "exclusion_patterns": [],
        "tray_behavior": "close_to_tray",
        "reload_interval_minutes": 15,
        "show_tags_column": True,
    },
    "sources": {
        "recent_windows": {"enabled": True, "max_age_days": 0},
        "recent_linux_gnome": {"enabled": True, "max_age_days": 0},
        "office_recent": {"enabled": True, "max_age_days": 0},
        "edge_favorites": {
            "enabled": True,
            "folder_tags_enabled": True,
            "folder_name_exclusion_patterns": [],
        },
        "edge_history": {"enabled": True, "max_age_days": 30},
        "brave_favorites": {
            "enabled": True,
            "folder_tags_enabled": True,
            "folder_name_exclusion_patterns": [],
        },
        "brave_history": {"enabled": True, "max_age_days": 30},
    },
    "colors": {
        "web": "#0066CC",
        "folder": "#FF9500",
        "file": "#333333",
        "sharepoint": "#7038C8",
        "unknown": "#999999",
    },
    "colors_dark": {
        "web": "#4DA6FF",
        "folder": "#FFB340",
        "file": "#CCCCCC",
        "sharepoint": "#9B6FE0",
        "unknown": "#BBBBBB",
    },
    "extensions": {
        ".xlsx": "#43A047",
        ".xls": "#43A047",
        ".pptx": "#FB8C00",
        ".ppt": "#FB8C00",
        ".docx": "#1E88E5",
        ".doc": "#1E88E5",
        ".pdf": "#E53935",
        ".one": "#8E24AA",
        ".onetoc2": "#8E24AA",
    },
    "extensions_dark": {
        ".xlsx": "#66BB6A",
        ".xls": "#66BB6A",
        ".pptx": "#FFA726",
        ".ppt": "#FFA726",
        ".docx": "#42A5F5",
        ".doc": "#42A5F5",
        ".pdf": "#EF5350",
        ".one": "#AB47BC",
        ".onetoc2": "#AB47BC",
    },
    "extension_groups": [],
}


def _load_config() -> dict:
    """Load config from ~/.link4000/config.toml, falling back to defaults."""
    if not os.path.exists(_CONFIG_PATH):
        return _DEFAULTS.copy()

    import tomllib

    with open(_CONFIG_PATH, "rb") as f:
        return tomllib.load(f)

    return _DEFAULTS.copy()


_config = None


def set_config_path(path: str) -> None:
    """Override the config file path.

    Must be called before any config access.  If the config has already been
    loaded it will be reloaded from the new path on next access.

    Args:
        path: Filesystem path to the TOML config file.
    """
    global _CONFIG_PATH, _config
    _CONFIG_PATH = os.path.expanduser(path)
    _config = None


def _get_config() -> dict:
    """Return the cached configuration dictionary, loading it on first access.

    Returns:
        The parsed TOML configuration as a nested dict.
    """
    global _config
    if _config is None:
        _config = _load_config()
    return _config


def detect_system_theme() -> str:
    """Return "dark" or "light" based on the OS color scheme.

    Queries Qt's style hints to determine the system-wide color scheme.
    Falls back to "light" if no QApplication exists or the API is unavailable.

    Returns:
        "dark" if the system is in dark mode, "light" otherwise.
    """
    try:
        from PySide6.QtGui import QGuiApplication, Qt

        app = QGuiApplication.instance()
        if app is None:
            return "light"
        hints = app.styleHints()
        if hints is None or not hasattr(hints, "colorScheme"):
            return "light"
        if hints.colorScheme() == Qt.ColorScheme.Dark:
            return "dark"
        return "light"
    except (ImportError, AttributeError, RuntimeError):
        return "light"


def get_color_for_link(url: str, link_type: str, extension: str = "") -> QColor:
    """
    Return a QColor for the given link based on its type and extension.

    Uses the ``[colors]`` section in light mode and the ``[colors_dark]``
    section (with ``[extensions_dark]``) when the resolved theme is dark.

    For file links with an extension the color is resolved in this order:
    explicitly configured entry in ``[extensions]``/``[extensions_dark]``,
    then the color of the first ``[[extension_groups]]`` containing the
    extension, then the built-in default extension color, then ``colors.file``.

    Args:
        url: The link URL/path
        link_type: One of "web", "folder", "file", "sharepoint", "unknown"
        extension: File extension (e.g., ".pdf") or empty string

    Returns:
        QColor for the foreground role
    """
    from PySide6.QtGui import QColor

    cfg = _get_config()
    theme = get_theme()

    if theme == "dark":
        colors_section = "colors_dark"
        ext_section = "extensions_dark"
    else:
        colors_section = "colors"
        ext_section = "extensions"

    colors = cfg.get(colors_section, _DEFAULTS[colors_section])
    default_colors = _DEFAULTS[colors_section]
    default_ext = _DEFAULTS[ext_section]

    if link_type == "web":
        color_str = colors.get("web", default_colors["web"])
    elif link_type == "folder":
        color_str = colors.get("folder", default_colors["folder"])
    elif link_type == "sharepoint":
        color_str = colors.get("sharepoint", default_colors["sharepoint"])
    elif link_type == "file":
        if extension:
            ext_lower = extension.lower()
            # Only entries explicitly present in the user's config file take
            # precedence over extension groups; the built-in defaults do not.
            # (When no config file exists, cfg contains the defaults and no
            # groups can be configured, so this behaves like before.)
            user_extensions = cfg.get(ext_section, {})
            if ext_lower in user_extensions:
                color_str = user_extensions[ext_lower]
            else:
                group_color = _get_extension_group_color(ext_lower, theme)
                if group_color is not None:
                    color_str = group_color
                elif ext_lower in default_ext:
                    color_str = default_ext[ext_lower]
                else:
                    color_str = colors.get("file", default_colors["file"])
        else:
            color_str = colors.get("file", default_colors["file"])
    else:
        color_str = colors.get("unknown", default_colors["unknown"])

    return QColor(color_str)


# Prefix used to identify extension groups in the selected-types filter sets.
EXTENSION_GROUP_PREFIX = "group:"


def _normalize_extension(ext: str) -> str:
    """Normalize a file extension to lowercase with a leading dot.

    Args:
        ext: Raw extension string from the configuration.

    Returns:
        Normalized extension (e.g. ".png"), or an empty string if the
        input contains nothing but whitespace.
    """
    ext = ext.strip().lower()
    if ext and not ext.startswith("."):
        ext = "." + ext
    return ext


def get_extension_groups() -> list[dict]:
    """Return the configured extension groups, validated and normalized.

    Reads the ``[[extension_groups]]`` array of tables from config.toml. Each
    group defines a ``name``, a ``color`` (light theme), an optional
    ``color_dark`` (falls back to ``color``) and a list of ``extensions``.
    Extensions are normalized to lowercase with a leading dot. Invalid or
    incomplete group definitions are skipped. If an extension appears in
    multiple groups, the first group in config order wins.

    Returns:
        List of dicts with keys ``name``, ``color``, ``color_dark`` and
        ``extensions`` (list of normalized extension strings).
    """
    cfg = _get_config()
    raw_groups = cfg.get("extension_groups", [])
    if not isinstance(raw_groups, list):
        return []

    groups: list[dict] = []
    seen_names: set[str] = set()
    seen_extensions: set[str] = set()
    for raw in raw_groups:
        if not isinstance(raw, dict):
            continue
        name = raw.get("name")
        color = raw.get("color")
        extensions = raw.get("extensions", [])
        if not isinstance(name, str) or not name.strip():
            continue
        if name in seen_names:
            continue
        if not isinstance(color, str) or not color:
            continue
        if not isinstance(extensions, list) or not all(
            isinstance(e, str) and e.strip() for e in extensions
        ):
            continue
        color_dark = raw.get("color_dark", color)
        if not isinstance(color_dark, str) or not color_dark:
            color_dark = color

        normalized_exts = []
        for ext in extensions:
            normalized = _normalize_extension(ext)
            if not normalized:
                continue
            if normalized in seen_extensions:
                continue
            seen_extensions.add(normalized)
            normalized_exts.append(normalized)
        if not normalized_exts:
            continue

        seen_names.add(name)
        groups.append(
            {
                "name": name,
                "color": color,
                "color_dark": color_dark,
                "extensions": normalized_exts,
            }
        )
    return groups


def _get_extension_group_color(extension: str, theme: str) -> str | None:
    """Return the color string of the first extension group containing *extension*.

    Args:
        extension: Normalized file extension (lowercase, with leading dot).
        theme: Active theme, ``"light"`` or ``"dark"``.

    Returns:
        The group's ``color_dark`` in dark mode or ``color`` in light mode,
        or None if no configured group contains the extension.
    """
    for group in get_extension_groups():
        if extension in group["extensions"]:
            return group["color_dark"] if theme == "dark" else group["color"]
    return None


def get_sharepoint_patterns() -> list:
    """
    Return the list of regex patterns for detecting SharePoint URLs.
    """
    cfg = _get_config()
    global_cfg = cfg.get("global", {})
    return global_cfg.get(
        "sharepoint_patterns", _DEFAULTS["global"]["sharepoint_patterns"]
    )


def get_exclusion_patterns() -> list:
    """
    Return the list of glob patterns for excluding recent items from the link list.
    """
    cfg = _get_config()
    global_cfg = cfg.get("global", {})
    return global_cfg.get(
        "exclusion_patterns", _DEFAULTS["global"]["exclusion_patterns"]
    )


def get_links_file_path() -> str:
    """
    Return the path to links.json as configured in config.toml [global] section.
    If not configured (empty string) or config doesn't exist, returns the default
    path: ~/.link4000/links.json
    """
    cfg = _get_config()
    global_cfg = cfg.get("global", {})
    links_file = global_cfg.get("links_file", "")
    if links_file:
        return os.path.expanduser(links_file)
    return os.path.join(os.path.expanduser("~/.link4000"), "links.json")


def get_theme() -> str:
    """Return the current system theme.

    Always detects the OS color scheme via Qt's styleHints.

    Returns:
        ``"light"`` or ``"dark"``.
    """
    return detect_system_theme()


_TRAY_BEHAVIOR_VALUES = {"close_to_tray", "minimize_to_tray", "normal"}


def get_tray_behavior() -> str:
    """
    Return the tray behavior setting from config.toml [global] section.

    Returns one of:
    - "close_to_tray": X button hides to tray, minimize goes to taskbar (default)
    - "minimize_to_tray": minimize hides to tray, X button closes normally
    - "normal": minimize to taskbar and close normally (no tray icon)
    """
    cfg = _get_config()
    global_cfg = cfg.get("global", {})
    value = global_cfg.get("tray_behavior", _DEFAULTS["global"]["tray_behavior"])
    if value not in _TRAY_BEHAVIOR_VALUES:
        return _DEFAULTS["global"]["tray_behavior"]
    return value


def get_show_tags_column() -> bool:
    """
    Return whether the Tags column is shown in the main window.

    Reads ``show_tags_column`` from config.toml [global] section. Non-boolean
    values fall back to the default (``True``).

    Returns:
        True if the Tags column should be displayed, False otherwise.
    """
    cfg = _get_config()
    global_cfg = cfg.get("global", {})
    value = global_cfg.get("show_tags_column", _DEFAULTS["global"]["show_tags_column"])
    if not isinstance(value, bool):
        return _DEFAULTS["global"]["show_tags_column"]
    return value


def get_enabled_sources() -> list[str]:
    """Return the list of enabled source plugin names.

    Checks the 'enabled' config option for each registered source plugin.
    Sources default to enabled (True) if not explicitly configured.

    Returns:
        List of source names that should be loaded.
    """
    from link4000.data.source_registry import SourceRegistry

    SourceRegistry._ensure_plugins_loaded()
    registered = SourceRegistry.get_registered_sources()

    enabled = []
    for name in registered:
        source_cfg = get_source_config(name)
        if source_cfg.get("enabled", True):
            enabled.append(name)
    return enabled


def get_source_config(source_name: str) -> dict:
    """Return the configuration dictionary for a specific source plugin.

    Reads from [sources.<source_name>] section in config.toml, merging with
    defaults defined in _DEFAULTS.

    Args:
        source_name: The name of the source plugin (e.g., "recent_windows").

    Returns:
        Dictionary of configuration options for the source plugin.
    """
    cfg = _get_config()
    sources_cfg = cfg.get("sources", _DEFAULTS["sources"])

    default_source_cfg = _DEFAULTS["sources"].get(source_name, {})

    stored_source_cfg = sources_cfg.get(source_name, {})

    merged = default_source_cfg.copy()
    merged.update(stored_source_cfg)
    return merged


def get_reload_interval_minutes() -> int:
    """Return the reload interval in minutes for auto-reloading dynamic sources.

    A value of 0 disables automatic reloading. Negative values are clamped
    to 0. User-defined values from config.toml [global] override the default.

    Returns:
        The reload interval in minutes (>= 0).
    """
    cfg = _get_config()
    global_cfg = cfg.get("global", {})
    value = global_cfg.get(
        "reload_interval_minutes", _DEFAULTS["global"]["reload_interval_minutes"]
    )
    if not isinstance(value, int):
        # Non-integer values fall back to default
        return _DEFAULTS["global"]["reload_interval_minutes"]
    if value < 0:
        return 0
    return value


def get_azure_cli_path() -> str:
    """Return the path to the Azure CLI executable.

    Reads from [onedrive] azure_cli_path config option.
    Defaults to "az" (PATH lookup) if not configured.

    Returns:
        Path to Azure CLI executable or "az" for PATH lookup.
    """
    cfg = _get_config()
    onedrive_cfg = cfg.get("onedrive", {})
    return onedrive_cfg.get("azure_cli_path", "az")


def get_full_config() -> dict:
    """Return the full configuration with defaults merged.

    Returns a complete configuration dictionary with all default values,
    where user-defined values override the defaults.

    Returns:
        Complete configuration dictionary with defaults merged.
    """
    import copy

    user_cfg = _get_config()
    full_cfg = copy.deepcopy(_DEFAULTS)

    def merge_dict(base: dict, override: dict) -> dict:
        """Recursively merge override dict into base dict."""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                merge_dict(base[key], value)
            else:
                base[key] = value
        return base

    merge_dict(full_cfg, user_cfg)
    return full_cfg


def ensure_config_exists() -> None:
    """Create default config.toml if it doesn't exist."""
    if os.path.exists(_CONFIG_PATH):
        return

    os.makedirs(os.path.dirname(_CONFIG_PATH), exist_ok=True)

    default_config = f"""# Link4000 Configuration
# Editor support (autocompletion/tooltips): schema at
# {CONFIG_SCHEMA_URL}
#:schema {CONFIG_SCHEMA_URL}

[global]
# Path to the links.json file (leave empty for default: ~/.link4000/links.json)
# links_file = "/path/to/links.json"

# Regex patterns for detecting SharePoint/OneDrive URLs (matched against the full URL)
# sharepoint_patterns = [
#     'sharepoint\\.com/.*',
#     'onedrive\\.live\\.com/.*',
# ]

# Regex patterns for excluding recent items from appearing in the link list.
# Items whose URL or path matches any pattern will be filtered out.
# exclusion_patterns = [
#     '.*\\.internal\\.company\\.com.*',
#     '.*/temp/.*',
# ]

# Window close and minimize behavior:
#   "close_to_tray"   - X button hides to tray, minimize goes to taskbar (default)
#   "minimize_to_tray" - minimize hides to tray, X button closes normally
#   "normal"           - minimize to taskbar and close normally (no tray icon)
# tray_behavior = "close_to_tray"

# Auto-reload interval for dynamic sources in minutes (default 15).
# Set to 0 to disable automatic reloading.
# reload_interval_minutes = 15

# Show the "Tags" column in the main window (default true).
# When disabled, the tags are shown in the title tooltip instead.
# show_tags_column = true

# Per-source configuration options:
# Each source can have its own config section under [sources.<source_name>]
# Set enabled = false to disable a source (defaults to true).

# Windows recent files config:
[sources.recent_windows]
# Set to false to disable this source
enabled = true
# Maximum age in days for recent items (0 = no limit)
max_age_days = 0

# Linux/GNOME recent files config:
[sources.recent_linux_gnome]
# Set to false to disable this source
enabled = true
# Maximum age in days for recent items (0 = no limit)
max_age_days = 0

# Office recent documents config:
[sources.office_recent]
# Set to false to disable this source
enabled = true
# Maximum age in days for recent items (0 = no limit)
max_age_days = 0

# Edge browser favorites config:
[sources.edge_favorites]
# Set to false to disable this source
enabled = true
# Convert the favorites folder path into tags (default: true)
# folder_tags_enabled = true
# Regex patterns matched against the folder path below the browser's root
# folder, which always has a leading and trailing "/" (e.g. "/Arbeit/Projekt/").
# Matched parts are removed before the remaining segments become tags.
# Example: with ["^/Arbeit/"] a link in <root>/Arbeit/Projekte only gets
# the tag 'Projekte'.
# folder_name_exclusion_patterns = []

# Edge browser history config:
[sources.edge_history]
# Set to false to disable this source
enabled = true
# Maximum age in days for history items (0 = no limit)
max_age_days = 30

# Brave browser favorites config (reads all profiles):
[sources.brave_favorites]
# Set to false to disable this source
enabled = true
# Convert the favorites folder path into tags (default: true)
# folder_tags_enabled = true
# Regex patterns matched against the folder path below the browser's root
# folder, which always has a leading and trailing "/" (e.g. "/Arbeit/Projekt/").
# Matched parts are removed before the remaining segments become tags.
# folder_name_exclusion_patterns = []

# Brave browser history config (reads all profiles):
[sources.brave_history]
# Set to false to disable this source
enabled = true
# Maximum age in days for history items (0 = no limit)
max_age_days = 30

[colors]
web = "#0066CC"
folder = "#FF9500"
file = "#333333"
sharepoint = "#7038C8"
unknown = "#999999"

[extensions]
".xlsx" = "#43A047"
".xls" = "#43A047"
".pptx" = "#FB8C00"
".ppt" = "#FB8C00"
".docx" = "#1E88E5"
".doc" = "#1E88E5"
".pdf" = "#E53935"
".one" = "#8E24AA"
".onetoc2" = "#8E24AA"

# Dark mode colors (used when theme = "system" and the OS is in dark mode,
# or when theme = "dark"). If a section here is missing, the [colors]
# defaults are used as fallback.
# [colors_dark]
# web = "#4DA6FF"
# folder = "#FFB340"
# file = "#CCCCCC"
# sharepoint = "#9B6FE0"
# unknown = "#BBBBBB"

[extensions_dark]
".xlsx" = "#66BB6A"
".xls" = "#66BB6A"
".pptx" = "#FFA726"
".ppt" = "#FFA726"
".docx" = "#42A5F5"
".doc" = "#42A5F5"
".pdf" = "#EF5350"
".one" = "#AB47BC"
".onetoc2" = "#AB47BC"

# Extension groups: sets of file extensions sharing a color. Group colors are
# used for links whose extension is not configured explicitly in the
# [extensions] / [extensions_dark] tables above. Selected groups can also be
# used as filters in the "Types" filter dialog.
# [[extension_groups]]
# name = "Pictures"
# color = "#FF9800"
# color_dark = "#FFFFFF"
# extensions = [".png", ".jpg", ".jpeg"]
#
# [[extension_groups]]
# name = "Office documents"
# color = "#1E88E5"
# color_dark = "#FEFEFE"
# extensions = [".doc", ".docx"]

# OneDrive/SharePoint resolution configuration
# [onedrive]
# Optional: override the Azure CLI executable path
# azure_cli_path = "az"  # Default: "az" (uses PATH lookup)
# Examples: "C:/Program Files/Microsoft SDKs/Azure/az.exe", "/usr/local/bin/az"
"""

    with open(_CONFIG_PATH, "w") as f:
        f.write(default_config)
