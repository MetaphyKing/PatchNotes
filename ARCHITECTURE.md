# PatchNotes - Architecture Design

**Phase 3 of 9 - Build Protocol V1.0**
**Date:** March 12, 2026
**Builder:** ATLAS (Team Brain)

---

## ARCHITECTURAL OVERVIEW

PatchNotes is a single-file CLI tool with JSON-based storage. No external dependencies.

```
                    ┌─────────────────────────────────┐
                    │          patchnotes.py           │
                    │                                  │
                    │  ┌───────────┐  ┌────────────┐  │
                    │  │    CLI    │  │  Storage   │  │
                    │  │ (argparse)│  │  Manager   │  │
                    │  └─────┬─────┘  └─────┬──────┘  │
                    │        │              │          │
                    │  ┌─────▼─────────────▼──────┐   │
                    │  │       PatchNotes Core     │   │
                    │  │  - Release management     │   │
                    │  │  - Entry management       │   │
                    │  │  - Version validation     │   │
                    │  └─────────────┬─────────────┘   │
                    │                │                  │
                    │  ┌─────────────▼─────────────┐   │
                    │  │      Export Engine        │   │
                    │  │  - markdown               │   │
                    │  │  - html                   │   │
                    │  │  - discord                │   │
                    │  │  - email                  │   │
                    │  │  - text                   │   │
                    │  │  - json                   │   │
                    │  └───────────────────────────┘   │
                    └─────────────────────────────────┘
                                    │
                              ┌─────▼──────┐
                              │  ~/.patchnotes/  │
                              │  releases.json   │
                              └────────────┘
```

---

## CORE COMPONENTS

### 1. PatchNotes (Main Class)

```python
class PatchNotes:
    def __init__(self, project: str = "default", data_dir: Path = None)
    def new_release(self, version: str, title: str = "") -> dict
    def add_entry(self, category: str, text: str, version: str = None) -> dict
    def list_entries(self, version: str = None) -> list
    def delete_entry(self, entry_id: str, version: str = None) -> bool
    def publish(self, version: str = None) -> dict
    def export(self, version: str = None, format: str = "markdown") -> str
    def history(self, limit: int = 10) -> list
    def status(self) -> dict
    def get_draft(self) -> dict | None
    def get_release(self, version: str) -> dict | None
```

### 2. Storage Manager

```python
class StorageManager:
    def __init__(self, data_dir: Path)
    def load(self, project: str) -> dict
    def save(self, project: str, data: dict) -> bool
    def backup(self, project: str) -> Path
    def list_projects(self) -> list
```

### 3. Export Engine

```python
class ExportEngine:
    def export(self, release: dict, format: str) -> str
    def _to_markdown(self, release: dict) -> str
    def _to_html(self, release: dict) -> str
    def _to_discord(self, release: dict) -> str
    def _to_email(self, release: dict) -> str
    def _to_text(self, release: dict) -> str
    def _to_json(self, release: dict) -> str
```

### 4. Validator

```python
def validate_version(version: str) -> bool  # Semantic versioning + beta/alpha
def validate_category(category: str) -> bool  # Must be in CATEGORIES
def sanitize_entry_text(text: str) -> str  # Strip control chars, trim
```

---

## DATA SCHEMA

### Release Record

```json
{
  "version": "v1.2.3",
  "title": "The Big Update",
  "status": "published",
  "created_at": "2026-03-12T12:00:00Z",
  "published_at": "2026-03-12T15:30:00Z",
  "project": "default",
  "entries": [
    {
      "id": "abc123",
      "category": "New",
      "text": "Added dark mode support",
      "added_at": "2026-03-12T12:05:00Z"
    },
    {
      "id": "def456",
      "category": "Fixed",
      "text": "Fixed crash on startup when config file is missing",
      "added_at": "2026-03-12T12:10:00Z"
    }
  ]
}
```

### Storage File (~/.patchnotes/[project].json)

```json
{
  "project": "default",
  "draft": { <release-record or null> },
  "published": [
    { <release-record>, ... }
  ],
  "created_at": "2026-01-01T00:00:00Z",
  "last_updated": "2026-03-12T12:00:00Z"
}
```

---

## CLI INTERFACE

### Commands

| Command | Description |
|---------|-------------|
| `new <version> [title]` | Create new draft release |
| `add <category> <text>` | Add entry to current draft |
| `list [version]` | List entries in draft (or specific version) |
| `delete <id>` | Delete an entry from draft |
| `publish [version]` | Finalize the draft as published |
| `export [version] --format` | Export release notes |
| `history [--limit N]` | Show published release history |
| `status` | Show current project status |
| `projects` | List all projects |

### Flags

```
--project, -p   Project name (default: "default")
--format, -f    Export format: markdown|html|discord|email|text|json
--output, -o    Write output to file
--limit, -n     Limit history results
--version       Show tool version
--help, -h      Show help
```

### Example Usage

```bash
# Create new release
patchnotes new v1.5.0 "Spring Cleaning Update"

# Add entries
patchnotes add new "Added bulk import feature for CSV files"
patchnotes add fixed "Fixed incorrect date format in reports"
patchnotes add changed "Improved dashboard loading speed by 40%"

# Review the draft
patchnotes list

# Publish it
patchnotes publish

# Export for Discord
patchnotes export --format discord v1.5.0

# View history
patchnotes history --limit 5
```

---

## ENTRY CATEGORIES

```python
CATEGORIES = [
    "New",           # New features
    "Fixed",         # Bug fixes
    "Changed",       # Changed behavior
    "Removed",       # Removed features
    "Security",      # Security improvements
    "Performance",   # Performance improvements
    "Known Issues",  # Known problems (not fixed yet)
    "Coming Soon",   # Sneak peek at next version
]
```

---

## EXPORT FORMATS

### Markdown (default)
```markdown
## v1.5.0 - Spring Cleaning Update
*March 12, 2026*

### New
- Added bulk import feature for CSV files

### Fixed
- Fixed incorrect date format in reports

### Changed
- Improved dashboard loading speed by 40%
```

### Discord
```
**v1.5.0 - Spring Cleaning Update**
March 12, 2026

:new: **New**
- Added bulk import feature for CSV files

:wrench: **Fixed**
- Fixed incorrect date format in reports

:arrows_counterclockwise: **Changed**
- Improved dashboard loading speed by 40%
```

### HTML
```html
<article class="patch-notes">
  <h2>v1.5.0 - Spring Cleaning Update</h2>
  <p class="date">March 12, 2026</p>
  <section class="category">
    <h3>New</h3>
    <ul>
      <li>Added bulk import feature for CSV files</li>
    </ul>
  </section>
  ...
</article>
```

### Email (plain text, copy-paste ready)
```
Subject: Release Notes: v1.5.0 - Spring Cleaning Update

What's new in version 1.5.0 (March 12, 2026):

NEW:
  * Added bulk import feature for CSV files

FIXED:
  * Fixed incorrect date format in reports

CHANGED:
  * Improved dashboard loading speed by 40%
```

### Text
```
v1.5.0 - Spring Cleaning Update
Released: March 12, 2026
=====================================

[NEW]
  - Added bulk import feature for CSV files

[FIXED]
  - Fixed incorrect date format in reports
```

---

## ERROR HANDLING

```
Input Validation:
- Version strings: validated against semantic versioning regex
- Category names: validated against CATEGORIES list (case-insensitive)
- Entry text: stripped of control chars, max 500 chars
- Duplicate versions: prevented with clear error message

Storage:
- Atomic writes: write to .tmp, then rename (prevents corruption)
- Backup: auto-backup before overwrite in save()
- Missing file: graceful init on first run

CLI:
- All errors print [ERROR] prefix (ASCII safe)
- Exit code 0 = success, 1 = error
- Helpful error messages with tips
```

---

## PHASE 3 QUALITY SCORE

- [x] Core components designed (25 pts) = 25/25
- [x] Data schema defined (25 pts) = 25/25
- [x] CLI interface designed (25 pts) = 25/25
- [x] Error handling planned (25 pts) = 25/25

**TOTAL: 100/100**

---

*Phase 3 Complete - Proceeding to Phase 4: Implementation*
