# PatchNotes - Usage Examples

> 12 real-world examples, from first use to advanced workflows.

---

## Table of Contents

1. [Example 1: First Time Setup](#example-1-first-time-setup)
2. [Example 2: Basic Release Workflow](#example-2-basic-release-workflow)
3. [Example 3: Discord Game Patch Notes](#example-3-discord-game-patch-notes)
4. [Example 4: GitHub Release Notes (Markdown)](#example-4-github-release-notes-markdown)
5. [Example 5: Customer Email Announcement](#example-5-customer-email-announcement)
6. [Example 6: Multi-Project Management](#example-6-multi-project-management)
7. [Example 7: Editing a Draft](#example-7-editing-a-draft)
8. [Example 8: All Categories Showcase](#example-8-all-categories-showcase)
9. [Example 9: Python API Integration](#example-9-python-api-integration)
10. [Example 10: Team Brain Agent Workflow](#example-10-team-brain-agent-workflow)
11. [Example 11: SaaS Product with Security Notes](#example-11-saas-product-with-security-notes)
12. [Example 12: View Full Release History](#example-12-view-full-release-history)

---

## Example 1: First Time Setup

**Scenario:** First time using PatchNotes. Verify installation and see help.

```bash
# Verify installation
python patchnotes.py --version
# PatchNotes 1.0.0 | PatchNotes by ATLAS (Team Brain)

# See all commands
python patchnotes.py --help

# List valid categories
python patchnotes.py categories
# Entry Categories (8):
#   [NEW]  New
#   [FIX]  Fixed
#   [CHG]  Changed
#   ...

# List export formats
python patchnotes.py formats
# Export Formats:
#   markdown    Standard markdown changelog block
#   html        Self-contained <article> HTML
#   discord     Discord-formatted with emoji headers
#   email       Plain-text email body with Subject: line
#   text        ASCII-art plain text for terminal display
#   json        Raw JSON of the full release record
```

**What You Learned:**
- How to verify installation
- All available commands
- Valid categories and export formats

---

## Example 2: Basic Release Workflow

**Scenario:** Typical release notes cycle for a Python library update.

```bash
# Step 1: Create draft
patchnotes new v1.5.0 "Performance Release"
# [OK] Draft created: v1.5.0 - Performance Release

# Step 2: Add entries throughout development
patchnotes add new "Added streaming support for large files"
patchnotes add fixed "Fixed off-by-one error in page counter"
patchnotes add performance "Processing speed improved by 35%"
patchnotes add changed "Config file format updated to TOML"

# Step 3: Review before publishing
patchnotes list
# Draft: v1.5.0 - Performance Release
#
#   [NEW] New
#     [abc123] Added streaming support for large files
#
#   [FIX] Fixed
#     [def456] Fixed off-by-one error in page counter
#
#   [PRF] Performance
#     [ghi789] Processing speed improved by 35%
#
#   [CHG] Changed
#     [jkl012] Config file format updated to TOML

# Step 4: Publish
patchnotes publish
# [OK] Published: v1.5.0 - Performance Release (4 entries)
# Export: patchnotes export v1.5.0 --format discord

# Step 5: Export to markdown
patchnotes export v1.5.0 --format markdown
```

**Expected Markdown Output:**
```markdown
## v1.5.0 - Performance Release
*March 12, 2026*

### New
- Added streaming support for large files

### Fixed
- Fixed off-by-one error in page counter

### Performance
- Processing speed improved by 35%

### Changed
- Config file format updated to TOML
```

**What You Learned:**
- Full new-to-export workflow
- Category ordering is automatic
- Entry IDs shown in list view

---

## Example 3: Discord Game Patch Notes

**Scenario:** A game developer posting patch notes to their Discord server.

```bash
# Create the patch
patchnotes new v0.14.2 "Weekly Balance Patch" --project awesome-game

# Add balance changes
patchnotes add fixed "Fixed rare crash when entering boss arena" --project awesome-game
patchnotes add changed "Fire Mage damage reduced by 8%" --project awesome-game
patchnotes add changed "Ice Shield duration increased from 3s to 5s" --project awesome-game
patchnotes add performance "Improved FPS in dense forest areas by 20%" --project awesome-game
patchnotes add known "Multiplayer voice chat may cut out on long sessions" --project awesome-game
patchnotes add coming "New desert biome in Patch 0.15!" --project awesome-game

# Publish and export
patchnotes publish --project awesome-game
patchnotes export v0.14.2 --format discord --project awesome-game
```

**Expected Discord Output:**
```
**v0.14.2 - Weekly Balance Patch**
March 12, 2026

:wrench: **Fixed**
- Fixed rare crash when entering boss arena

:arrows_counterclockwise: **Changed**
- Fire Mage damage reduced by 8%
- Ice Shield duration increased from 3s to 5s

:zap: **Performance**
- Improved FPS in dense forest areas by 20%

:warning: **Known Issues**
- Multiplayer voice chat may cut out on long sessions

:crystal_ball: **Coming Soon**
- New desert biome in Patch 0.15!
```

**What You Learned:**
- Discord format adds emoji per category
- Known Issues and Coming Soon are useful for transparency
- Multi-project via --project flag

---

## Example 4: GitHub Release Notes (Markdown)

**Scenario:** Create notes for a GitHub release, save to a file.

```bash
patchnotes new v2.0.0 "2.0 - Major Overhaul" --project mylibrary
patchnotes add new "Python 3.12 compatibility" --project mylibrary
patchnotes add new "Async/await support for all API calls" --project mylibrary
patchnotes add new "New batch processing API" --project mylibrary
patchnotes add changed "Renamed Client to APIClient (breaking change)" --project mylibrary
patchnotes add removed "Removed deprecated sync_connect() method" --project mylibrary
patchnotes add security "Fixed XSS vulnerability in template renderer" --project mylibrary
patchnotes publish --project mylibrary

# Export and save to file
patchnotes export v2.0.0 --format markdown --output RELEASE_NOTES.md --project mylibrary
# [OK] Exported to RELEASE_NOTES.md
```

**Expected RELEASE_NOTES.md:**
```markdown
## v2.0.0 - 2.0 - Major Overhaul
*March 12, 2026*

### New
- Python 3.12 compatibility
- Async/await support for all API calls
- New batch processing API

### Changed
- Renamed Client to APIClient (breaking change)

### Removed
- Removed deprecated sync_connect() method

### Security
- Fixed XSS vulnerability in template renderer
```

**What You Learned:**
- --output saves to file instead of stdout
- All 8 categories available

---

## Example 5: Customer Email Announcement

**Scenario:** Generate an email-ready release announcement for your customer newsletter.

```bash
patchnotes new v4.2.0 "April Update"
patchnotes add new "New dashboard with real-time charts"
patchnotes add new "Bulk export to Excel and PDF"
patchnotes add fixed "Fixed report generation timeout on large datasets"
patchnotes add performance "Reports now generate 50% faster"
patchnotes publish
patchnotes export v4.2.0 --format email
```

**Expected Email Output:**
```
Subject: Release Notes: v4.2.0 - April Update

What's new in v4.2.0 (April 12, 2026):

NEW:
  * New dashboard with real-time charts
  * Bulk export to Excel and PDF

FIXED:
  * Fixed report generation timeout on large datasets

PERFORMANCE:
  * Reports now generate 50% faster

---
This release was managed with PatchNotes.
```

**What You Learned:**
- Email format includes Subject: line for easy copy-paste
- Plain-text format works in all email clients

---

## Example 6: Multi-Project Management

**Scenario:** Managing release notes for 3 different projects simultaneously.

```bash
# Create drafts for 3 projects
patchnotes new v1.0.0 "Launch" --project frontend
patchnotes new v1.0.0 "Launch" --project backend
patchnotes new v1.0.0 "Launch" --project mobile

# Add entries per project
patchnotes add new "React 18 upgrade" --project frontend
patchnotes add new "FastAPI migration" --project backend
patchnotes add new "iOS 17 support" --project mobile

# Check all projects
patchnotes projects
#   Projects (3):
#     - backend
#     - frontend
#     - mobile

# Publish each independently
patchnotes publish --project frontend
patchnotes publish --project backend

# mobile is still draft
patchnotes status --project mobile
#   Project: mobile
#   [DRAFT]    v1.0.0 - Launch  (1 entry)
#   Published: 0 release(s)

# Export per project
patchnotes export v1.0.0 --format discord --project frontend
patchnotes export v1.0.0 --format markdown --project backend
```

**What You Learned:**
- Projects are completely isolated
- `projects` command shows all active projects
- Each project has independent draft/published state

---

## Example 7: Editing a Draft

**Scenario:** You added a wrong entry and need to fix it before publishing.

```bash
# Create draft
patchnotes new v1.1.0

# Add entries (made a typo in the second one)
patchnotes add new "Added CSV import functionality"
patchnotes add fixed "Fixed crsh on startup"  # typo!
patchnotes add performance "Startup is 25% faster"

# View draft with entry IDs
patchnotes list
# Draft: v1.1.0
#
#   [NEW] New
#     [a1b2c3] Added CSV import functionality
#
#   [FIX] Fixed
#     [d4e5f6] Fixed crsh on startup
#
#   [PRF] Performance
#     [g7h8i9] Startup is 25% faster

# Delete the typo entry
patchnotes delete d4e5f6
# [OK] Entry 'd4e5f6' deleted.

# Re-add with correct text
patchnotes add fixed "Fixed crash on startup when config file is missing"

# Verify
patchnotes list
# (shows corrected entry)

# Now publish
patchnotes publish
```

**What You Learned:**
- Entry IDs shown in `list` command
- `delete` accepts 4-8 char prefix of entry ID
- Entries can be re-added after deletion

---

## Example 8: All Categories Showcase

**Scenario:** Demonstrating all 8 categories and their aliases.

```bash
patchnotes new v9.9.9 "All Categories Demo"

# New (aliases: new, add, added)
patchnotes add new "Feature 1 via 'new' alias"
patchnotes add add "Feature 2 via 'add' alias"
patchnotes add added "Feature 3 via 'added' alias"

# Fixed (aliases: fix, fixed, bug, bugfix)
patchnotes add fix "Bug 1 via 'fix' alias"
patchnotes add bug "Bug 2 via 'bug' alias"

# Changed (aliases: change, changed, update)
patchnotes add update "Change 1 via 'update' alias"

# Removed (aliases: remove, removed, delete)
patchnotes add removed "Old feature removed"

# Security (aliases: security, sec)
patchnotes add sec "Security fix via 'sec' alias"

# Performance (aliases: perf, performance, speed)
patchnotes add perf "Speed improvement via 'perf' alias"

# Known Issues (aliases: known, issues, issue)
patchnotes add known "Known issue example"

# Coming Soon (aliases: coming, next, planned)
patchnotes add planned "Future feature via 'planned' alias"

patchnotes list
patchnotes publish
patchnotes export v9.9.9 --format text
```

**What You Learned:**
- All 8 categories demonstrated
- Aliases make typing faster
- Categories always output in canonical order

---

## Example 9: Python API Integration

**Scenario:** Using PatchNotes from a Python build script.

```python
#!/usr/bin/env python3
"""Build script that creates patch notes automatically."""

from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path("../AutoProjects/PatchNotes")))
from patchnotes import PatchNotes

def create_release_notes(version: str, build_info: dict) -> str:
    """Create and publish release notes from build data."""
    pn = PatchNotes(project="myapp")
    
    # Create draft
    pn.new_release(version, build_info.get("title", ""))
    
    # Add entries from build system
    for feature in build_info.get("features", []):
        pn.add_entry("new", feature)
    
    for fix in build_info.get("fixes", []):
        pn.add_entry("fixed", fix)
    
    for perf in build_info.get("performance", []):
        pn.add_entry("performance", perf)
    
    # Publish
    pn.publish()
    
    # Return Discord format
    return pn.export(version, fmt="discord")


# Example build_info from CI/CD
build_info = {
    "title": "Sprint 42 Release",
    "features": [
        "New user authentication with MFA",
        "Bulk data export feature",
    ],
    "fixes": [
        "Fixed session timeout bug",
        "Fixed race condition in file upload",
    ],
    "performance": [
        "API latency reduced by 30%",
    ],
}

discord_notes = create_release_notes("v3.5.0", build_info)
print(discord_notes)

# Could post to Discord webhook, Slack, etc.
```

**Expected Output:**
```
**v3.5.0 - Sprint 42 Release**
March 12, 2026

:sparkles: **New**
- New user authentication with MFA
- Bulk data export feature

:wrench: **Fixed**
- Fixed session timeout bug
- Fixed race condition in file upload

:zap: **Performance**
- API latency reduced by 30%
```

**What You Learned:**
- Python API for programmatic use
- Integration with build systems
- Automated release notes generation

---

## Example 10: Team Brain Agent Workflow

**Scenario:** ATLAS documenting a tool build session as patch notes.

```bash
# ATLAS starts a new tool build
patchnotes new v1.0.0 "PatchNotes - Initial Release" --project atlas-builds

# During Phase 4 (Implementation)
patchnotes add new "PatchNotes core class with 8 entry categories" --project atlas-builds
patchnotes add new "6 export formats: markdown/html/discord/email/text/json" --project atlas-builds
patchnotes add new "Multi-project support via --project flag" --project atlas-builds
patchnotes add new "Draft/Publish workflow with atomic writes" --project atlas-builds
patchnotes add new "10 CLI commands: new/add/list/delete/publish/discard/export/history/status/projects" --project atlas-builds

# After Phase 5 (Testing)
patchnotes add new "45 tests at 100% pass rate" --project atlas-builds
patchnotes add new "6 test classes covering all functionality" --project atlas-builds

# After Phase 6 (Documentation)
patchnotes add new "README.md: 500+ lines with full documentation" --project atlas-builds
patchnotes add new "EXAMPLES.md: 12 working examples" --project atlas-builds
patchnotes add new "CHEAT_SHEET.txt: complete quick reference" --project atlas-builds

# After Phase 9 (Deployment)
patchnotes add new "GitHub: https://github.com/DonkRonk17/PatchNotes" --project atlas-builds
patchnotes publish --project atlas-builds

# Export for Synapse announcement
patchnotes export v1.0.0 --format text --project atlas-builds
```

**What You Learned:**
- Use PatchNotes to track your own builds
- Builds become a searchable history
- Text format great for Synapse messages

---

## Example 11: SaaS Product with Security Notes

**Scenario:** Monthly release with security patches (requires special handling).

```bash
patchnotes new v5.3.1 "Security Patch Release"

# Security items first (important to communicate clearly)
patchnotes add security "Patched CVE-2026-1234: SQL injection in search"
patchnotes add security "Updated JWT library to address token forgery risk"

# Regular fixes
patchnotes add fixed "Fixed 500 error when deleting last team member"
patchnotes add fixed "Fixed date picker showing wrong timezone"

# Minor improvements
patchnotes add performance "Database queries optimized - 15% faster reports"

patchnotes publish

# Export for different audiences
patchnotes export v5.3.1 --format markdown -o CHANGELOG_5.3.1.md
patchnotes export v5.3.1 --format email -o customer_email.txt
patchnotes export v5.3.1 --format json -o release_v5.3.1.json

echo "All exports ready:"
ls -la *.md *.txt *.json
```

**What You Learned:**
- Security category appears prominently in all formats
- Multiple exports to different files in one session
- JSON export useful for APIs/integrations

---

## Example 12: View Full Release History

**Scenario:** Looking back at what changed across multiple releases.

```bash
# After several releases...
patchnotes history
#   Release History (default):
#   --------------------------------------------------
#   v3.0.0 - Major Overhaul
#   Status: published  |  Entries: 12  |  Date: 2026-03-12
#
#   v2.5.0 - Feature Pack
#   Status: published  |  Entries: 6   |  Date: 2026-02-20
#
#   v2.1.0 - Bug Fix Release
#   Status: published  |  Entries: 4   |  Date: 2026-01-15
#   ...

# See details for a specific old version
patchnotes list v2.1.0
#   Release: v2.1.0 - Bug Fix Release
#
#   [FIX] Fixed
#     [aaa111] Fixed crash when loading empty config
#     [bbb222] Fixed memory leak in worker thread
#     [ccc333] Fixed incorrect error message on auth failure
#
#   [CHG] Changed
#     [ddd444] Error logging now includes stack traces

# Export an old release to re-share
patchnotes export v2.1.0 --format discord
```

**What You Learned:**
- `history` shows all published releases
- `list <version>` shows details for any version
- Can export any historical release at any time

---

*PatchNotes v1.0.0 | Built by ATLAS (Team Brain) | For Logan Smith / Metaphy LLC*
