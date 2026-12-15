## FIXME
- icon disappears sometimes (after reload? when moving window across monitors?)
- intermittent Windows crash on link click: added structured logging + fixed missing try/except in `_open_parent_folder`; look at `~/.link4000/link4000.log` after next occurrence

## TODO
- resolve links on OneDrive to sharepoint URLs
- add dialog for managing exclusions (separate dialog or main list with hidden items shown?)
- UX: what buttons do we need in the main list?

## DONE
- add `brave_favorites` and `brave_history` source plugins scanning all Brave profiles (`Default` and `Profile *`) and deduplicating entries by URL (keeping the newest)
- keep the selected "Sort by" option when links are reloaded, so the combo selection stays in sync with the table and is restored correctly from `ui_state.json` after a restart
- expand the native-open Office extension map to macro-enabled/binary documents (`.docm`, `.xlsm`, `.xlsb`, `.pptm`, `.ppsx`, `.ppsm`, `.vsd`, `.vsdm`, `.mdb`, `.accde`, `.accdr`) and templates (`.dot/.dotx/.dotm`, `.xlt/.xltx/.xltm`, `.pot/.potx/.potm`, `.mpt`, `.accdt`)
- extract the real filename and parent folder from resolved SharePoint share URLs (`/:x:/r/...`), so the title is prefilled and the parent-folder actions are available for them
- add "Open Parent Folder" and "Copy Parent Folder" context-menu actions for normal path-based SharePoint URLs at folder/library-content depth (excluding share-token and Doc.aspx URLs)
- stop the browse ("…") button from overwriting an existing link's title in the Edit dialog; selecting a file path now leaves the title untouched, matching direct path entry
- add a "Saved first" sort option that places manually saved links above dynamic ones, keeping the previously active sort criterion as the secondary key (persisted via `ui_state.json` alongside `sort_role`)
- include the `#:schema` directive in the output of `--show-config`/`--show-default-config` (previously only the generated config.toml had it) via a shared `CONFIG_SCHEMA_URL` constant
- add a JSON schema for config.toml (`config.schema.json`), host it at https://mfs.name/link4000/config.schema.json via a GitHub Actions Pages workflow, and reference it from the generated config.toml via `#:schema` for editor autocompletion/tooltips
- convert `file://` URLs entered in the Add/Edit dialog to plain, percent-decoded file paths on save (Posix, Windows drive, and UNC variants; `file://localhost/...` is intentionally left unconverted)
- select the search field text (not only set focus) when the main window gains focus, so search terms can be overridden right away
- add `show_tags_column` config option ([global]); when disabled, tags are shown in the title tooltip instead
- add configurable `[[extension_groups]]` (shared name/color/color_dark/extension list) with color resolution (explicit `[extensions]`/`[extensions_dark]` entries win) and group filters in the Types section of the Filter dialog
- infer Office file type from SharePoint share tokens (`/:x:/`, `/:w:/`, `/:p:/`) for native open, link type, and colors
- fix SharePoint Doc.aspx title pre-fill to use `file=` filename instead of `Doc.aspx`
- add structured logging (file + stderr + sys.excepthook) and wrap all link-opening paths in try/except with traceback logging
- persist search term, active filters (tags/types/match mode), and full sort state (sorting_active, sort_column, sort_order) across app restarts via `ui_state.json` next to `links.json`; saved on true quit only, restored at startup after links are loaded
- include Edge favorites folder names as tags (toggleable via `folder_tags_enabled` in `[sources.edge_favorites]`); the browser's root folder is skipped structurally (no hard-coded root names), and `folder_name_exclusion_patterns` regexes match the canonical folder path below the root (`/a/b/`, leading and trailing slash) so parts can be stripped before the remaining segments become tags

## NOT PLANNED
- add auto-update mechanism ← this needs public distribution of a binary which introduces licensing issues
- add indexing of items to enable full text search ← out of scope, link4000 is a link manager, not a document management system
