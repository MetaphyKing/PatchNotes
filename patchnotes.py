#!/usr/bin/env python3
"""
PatchNotes - Human-Curated Release Notes Manager & Multi-Format Publisher

Manage versioned release notes for any project. Add entries by category,
organize under semantic version releases, and publish to multiple formats
(Discord, GitHub Releases, email, Markdown, HTML, plain text, JSON).

Unlike ChangeLog (auto-generated from git history), PatchNotes is entirely
human-curated -- write what matters to your users in the format they love.

Features:
- Zero external dependencies (Python stdlib only)
- Cross-platform: Windows, Linux, macOS
- 8 entry categories: New, Fixed, Changed, Removed, Security, Performance, Known Issues, Coming Soon
- 6 export formats: markdown, html, discord, email, text, json
- Multi-project support via --project flag
- Atomic writes (backup-before-overwrite, no corruption)
- Draft/Published workflow: draft -> edit -> publish -> export

Author: ATLAS (Team Brain)
For: Logan Smith / Metaphy LLC
Version: 1.0.0
Date: March 12, 2026
License: MIT

Usage:
  patchnotes new v1.2.0 "Spring Update"     # Create new draft
  patchnotes add new "Added dark mode"      # Add entry to draft
  patchnotes add fixed "Fixed crash on X"   # Add a fix entry
  patchnotes list                           # Show current draft
  patchnotes publish                        # Publish the draft
  patchnotes export v1.2.0 --format discord # Export to Discord format
  patchnotes history                        # Show release history
"""

import argparse
import json
import os
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

# ─── CONSTANTS ────────────────────────────────────────────────────────────────

__version__ = "1.0.0"
__tool__ = "PatchNotes"
__author__ = "ATLAS (Team Brain)"
__for__ = "Logan Smith / Metaphy LLC"

CATEGORIES = [
    "New",
    "Fixed",
    "Changed",
    "Removed",
    "Security",
    "Performance",
    "Known Issues",
    "Coming Soon",
]

CATEGORY_ALIASES = {
    "new": "New",
    "add": "New",
    "added": "New",
    "fix": "Fixed",
    "fixed": "Fixed",
    "bug": "Fixed",
    "bugfix": "Fixed",
    "change": "Changed",
    "changed": "Changed",
    "update": "Changed",
    "remove": "Removed",
    "removed": "Removed",
    "delete": "Removed",
    "security": "Security",
    "sec": "Security",
    "perf": "Performance",
    "performance": "Performance",
    "speed": "Performance",
    "known": "Known Issues",
    "known issues": "Known Issues",
    "issue": "Known Issues",
    "issues": "Known Issues",
    "coming": "Coming Soon",
    "coming soon": "Coming Soon",
    "next": "Coming Soon",
    "planned": "Coming Soon",
}

CATEGORY_ICONS = {
    "New": "[NEW]",
    "Fixed": "[FIX]",
    "Changed": "[CHG]",
    "Removed": "[REM]",
    "Security": "[SEC]",
    "Performance": "[PRF]",
    "Known Issues": "[KNW]",
    "Coming Soon": "[COM]",
}

CATEGORY_DISCORD_EMOJI = {
    "New": ":sparkles:",
    "Fixed": ":wrench:",
    "Changed": ":arrows_counterclockwise:",
    "Removed": ":wastebasket:",
    "Security": ":shield:",
    "Performance": ":zap:",
    "Known Issues": ":warning:",
    "Coming Soon": ":crystal_ball:",
}

VERSION_PATTERN = re.compile(
    r'^v?\d+\.\d+(\.\d+)?(-[a-zA-Z][a-zA-Z0-9\-\.]*)?(\+[a-zA-Z0-9\-\.]+)?$'
)

MAX_ENTRY_LENGTH = 500
MAX_TITLE_LENGTH = 120

DEFAULT_DATA_DIR = Path.home() / ".patchnotes"
DEFAULT_PROJECT = "default"

# ─── STORAGE ──────────────────────────────────────────────────────────────────


class StorageManager:
    """Handles JSON-based persistent storage for PatchNotes data."""

    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = data_dir or DEFAULT_DATA_DIR
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def _project_path(self, project: str) -> Path:
        safe_name = re.sub(r'[^\w\-]', '_', project)
        return self.data_dir / f"{safe_name}.json"

    def load(self, project: str = DEFAULT_PROJECT) -> dict:
        path = self._project_path(project)
        if not path.exists():
            return self._empty_project(project)
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return data
        except (json.JSONDecodeError, OSError):
            backup = self._backup_path(project)
            if backup.exists():
                with open(backup, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return self._empty_project(project)

    def save(self, project: str, data: dict) -> bool:
        path = self._project_path(project)
        tmp_path = path.with_suffix('.tmp')
        data["last_updated"] = _now_iso()
        try:
            if path.exists():
                import shutil
                shutil.copy2(str(path), str(self._backup_path(project)))
            with open(tmp_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            tmp_path.replace(path)
            return True
        except OSError as e:
            print(f"[ERROR] Failed to save data: {e}")
            if tmp_path.exists():
                tmp_path.unlink()
            return False

    def _backup_path(self, project: str) -> Path:
        safe_name = re.sub(r'[^\w\-]', '_', project)
        return self.data_dir / f"{safe_name}.backup.json"

    def _empty_project(self, project: str) -> dict:
        return {
            "project": project,
            "draft": None,
            "published": [],
            "created_at": _now_iso(),
            "last_updated": _now_iso(),
        }

    def list_projects(self) -> list:
        projects = []
        for f in self.data_dir.glob("*.json"):
            if not f.name.endswith(".backup.json"):
                projects.append(f.stem)
        return sorted(projects)


# ─── EXPORT ENGINE ────────────────────────────────────────────────────────────


class ExportEngine:
    """Converts release records into multiple output formats."""

    def export(self, release: dict, fmt: str = "markdown") -> str:
        fmt = fmt.lower().strip()
        handlers = {
            "markdown": self._to_markdown,
            "md": self._to_markdown,
            "html": self._to_html,
            "discord": self._to_discord,
            "email": self._to_email,
            "text": self._to_text,
            "txt": self._to_text,
            "json": self._to_json,
        }
        handler = handlers.get(fmt)
        if not handler:
            raise ValueError(
                f"Unknown format '{fmt}'. Valid: markdown, html, discord, email, text, json"
            )
        return handler(release)

    def _grouped_entries(self, release: dict) -> dict:
        """Group entries by category in canonical order."""
        grouped = {cat: [] for cat in CATEGORIES}
        for entry in release.get("entries", []):
            cat = entry.get("category", "Changed")
            if cat in grouped:
                grouped[cat].append(entry["text"])
        return {k: v for k, v in grouped.items() if v}

    def _format_date(self, release: dict) -> str:
        ts = release.get("published_at") or release.get("created_at", "")
        try:
            dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            return dt.strftime("%B %d, %Y").replace(" 0", " ")
        except (ValueError, AttributeError):
            return ts[:10] if ts else "Unknown Date"

    def _to_markdown(self, release: dict) -> str:
        version = release.get("version", "v?.?.?")
        title = release.get("title", "")
        date_str = self._format_date(release)
        grouped = self._grouped_entries(release)

        header = f"## {version}"
        if title:
            header += f" - {title}"
        lines = [header, f"*{date_str}*", ""]

        for cat, entries in grouped.items():
            lines.append(f"### {cat}")
            for e in entries:
                lines.append(f"- {e}")
            lines.append("")

        return "\n".join(lines).rstrip() + "\n"

    def _to_html(self, release: dict) -> str:
        version = release.get("version", "v?.?.?")
        title = release.get("title", "")
        date_str = self._format_date(release)
        grouped = self._grouped_entries(release)

        def esc(s: str) -> str:
            return (s.replace("&", "&amp;")
                     .replace("<", "&lt;")
                     .replace(">", "&gt;")
                     .replace('"', "&quot;"))

        heading = esc(version)
        if title:
            heading += f" - {esc(title)}"

        sections = []
        for cat, entries in grouped.items():
            items = "\n".join(f"      <li>{esc(e)}</li>" for e in entries)
            sections.append(
                f'  <section class="category">\n'
                f'    <h3>{esc(cat)}</h3>\n'
                f'    <ul>\n{items}\n'
                f'    </ul>\n'
                f'  </section>'
            )

        return (
            f'<article class="patch-notes">\n'
            f'  <h2>{heading}</h2>\n'
            f'  <p class="date">{esc(date_str)}</p>\n'
            + "\n".join(sections) +
            f'\n</article>\n'
        )

    def _to_discord(self, release: dict) -> str:
        version = release.get("version", "v?.?.?")
        title = release.get("title", "")
        date_str = self._format_date(release)
        grouped = self._grouped_entries(release)

        header = f"**{version}"
        if title:
            header += f" - {title}"
        header += "**"

        lines = [header, date_str, ""]

        for cat, entries in grouped.items():
            emoji = CATEGORY_DISCORD_EMOJI.get(cat, ":white_small_square:")
            lines.append(f"{emoji} **{cat}**")
            for e in entries:
                lines.append(f"- {e}")
            lines.append("")

        return "\n".join(lines).rstrip() + "\n"

    def _to_email(self, release: dict) -> str:
        version = release.get("version", "v?.?.?")
        title = release.get("title", "")
        date_str = self._format_date(release)
        grouped = self._grouped_entries(release)

        subject_line = f"Release Notes: {version}"
        if title:
            subject_line += f" - {title}"

        lines = [
            f"Subject: {subject_line}",
            "",
            f"What's new in {version} ({date_str}):",
            "",
        ]

        for cat, entries in grouped.items():
            lines.append(f"{cat.upper()}:")
            for e in entries:
                lines.append(f"  * {e}")
            lines.append("")

        lines.append("---")
        lines.append("This release was managed with PatchNotes.")

        return "\n".join(lines).rstrip() + "\n"

    def _to_text(self, release: dict) -> str:
        version = release.get("version", "v?.?.?")
        title = release.get("title", "")
        date_str = self._format_date(release)
        grouped = self._grouped_entries(release)

        header = version
        if title:
            header += f" - {title}"

        sep = "=" * min(len(header), 60)
        lines = [header, f"Released: {date_str}", sep, ""]

        for cat, entries in grouped.items():
            icon = CATEGORY_ICONS.get(cat, "[???]")
            lines.append(f"{icon} {cat}")
            for e in entries:
                lines.append(f"  - {e}")
            lines.append("")

        return "\n".join(lines).rstrip() + "\n"

    def _to_json(self, release: dict) -> str:
        return json.dumps(release, indent=2, ensure_ascii=False)


# ─── CORE CLASS ───────────────────────────────────────────────────────────────


class PatchNotes:
    """Main interface for PatchNotes release management."""

    def __init__(
        self,
        project: str = DEFAULT_PROJECT,
        data_dir: Optional[Path] = None,
    ):
        self.project = project
        self.storage = StorageManager(data_dir)
        self.exporter = ExportEngine()

    def _load(self) -> dict:
        return self.storage.load(self.project)

    def _save(self, data: dict) -> bool:
        return self.storage.save(self.project, data)

    # ── Release Management ────────────────────────────────────────────────────

    def new_release(self, version: str, title: str = "") -> dict:
        """Create a new draft release."""
        if not validate_version(version):
            raise ValueError(
                f"Invalid version '{version}'. "
                "Expected format: v1.2.3, 1.2.3, v2.0.0-beta, etc."
            )
        if title and len(title) > MAX_TITLE_LENGTH:
            raise ValueError(f"Title too long (max {MAX_TITLE_LENGTH} chars)")

        data = self._load()

        if data.get("draft"):
            raise ValueError(
                f"A draft already exists for '{data['draft']['version']}'. "
                "Publish or discard it before creating a new one."
            )

        version_norm = _normalize_version(version)
        for r in data.get("published", []):
            if r["version"] == version_norm:
                raise ValueError(f"Version '{version_norm}' already published.")

        draft = {
            "version": version_norm,
            "title": title.strip(),
            "status": "draft",
            "project": self.project,
            "created_at": _now_iso(),
            "published_at": None,
            "entries": [],
        }
        data["draft"] = draft
        self._save(data)
        return draft

    def add_entry(self, category: str, text: str) -> dict:
        """Add an entry to the current draft."""
        category = _normalize_category(category)
        if not category:
            raise ValueError(
                f"Unknown category. Valid categories: {', '.join(CATEGORIES)}"
            )
        text = text.strip()
        if not text:
            raise ValueError("Entry text cannot be empty.")
        if len(text) > MAX_ENTRY_LENGTH:
            raise ValueError(
                f"Entry text too long ({len(text)} chars, max {MAX_ENTRY_LENGTH})."
            )

        data = self._load()
        if not data.get("draft"):
            raise ValueError(
                "No draft exists. Create one first: patchnotes new <version>"
            )

        entry = {
            "id": _short_id(),
            "category": category,
            "text": text,
            "added_at": _now_iso(),
        }
        data["draft"]["entries"].append(entry)
        self._save(data)
        return entry

    def delete_entry(self, entry_id: str) -> bool:
        """Delete an entry from the current draft."""
        data = self._load()
        if not data.get("draft"):
            raise ValueError("No draft exists.")

        original = data["draft"]["entries"]
        filtered = [e for e in original if not e["id"].startswith(entry_id)]
        if len(filtered) == len(original):
            return False
        data["draft"]["entries"] = filtered
        self._save(data)
        return True

    def publish(self) -> dict:
        """Finalize the current draft as a published release."""
        data = self._load()
        if not data.get("draft"):
            raise ValueError("No draft to publish.")

        draft = data["draft"]
        draft["status"] = "published"
        draft["published_at"] = _now_iso()

        data["published"].insert(0, draft)
        data["draft"] = None
        self._save(data)
        return draft

    def discard_draft(self) -> bool:
        """Discard the current draft without publishing."""
        data = self._load()
        if not data.get("draft"):
            return False
        data["draft"] = None
        self._save(data)
        return True

    # ── Queries ───────────────────────────────────────────────────────────────

    def get_draft(self) -> Optional[dict]:
        """Return the current draft, or None."""
        return self._load().get("draft")

    def get_release(self, version: str) -> Optional[dict]:
        """Return a published release by version string."""
        version_norm = _normalize_version(version)
        data = self._load()
        for r in data.get("published", []):
            if r["version"] == version_norm:
                return r
        return None

    def list_entries(self, version: str = None) -> list:
        """Return entries for a given version (or draft if version=None)."""
        data = self._load()
        if version is None:
            release = data.get("draft")
        else:
            release = self.get_release(version)
        if not release:
            return []
        return release.get("entries", [])

    def history(self, limit: int = 10) -> list:
        """Return a list of published releases, newest first."""
        data = self._load()
        releases = data.get("published", [])
        return releases[:max(1, limit)]

    def status(self) -> dict:
        """Return project status summary."""
        data = self._load()
        draft = data.get("draft")
        published = data.get("published", [])
        return {
            "project": self.project,
            "draft": {
                "version": draft["version"] if draft else None,
                "entries": len(draft["entries"]) if draft else 0,
                "title": draft.get("title", "") if draft else "",
            },
            "published_count": len(published),
            "latest": published[0]["version"] if published else None,
        }

    def export(self, version: str = None, fmt: str = "markdown") -> str:
        """Export a release (or draft) to the specified format."""
        if version is None:
            release = self.get_draft()
            if not release:
                raise ValueError("No draft to export. Specify a version or create a draft.")
        else:
            release = self.get_release(version)
            if not release:
                raise ValueError(f"Version '{version}' not found.")
        return self.exporter.export(release, fmt)

    def list_projects(self) -> list:
        """Return all known projects."""
        return self.storage.list_projects()


# ─── UTILITY FUNCTIONS ────────────────────────────────────────────────────────


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _short_id() -> str:
    return uuid.uuid4().hex[:8]


def _normalize_version(version: str) -> str:
    """Normalize version to always start with 'v'."""
    v = version.strip()
    if not v.startswith("v"):
        v = "v" + v
    return v


def _normalize_category(category: str) -> Optional[str]:
    """Normalize category input to canonical category name."""
    cat_lower = category.lower().strip()
    if cat_lower in CATEGORY_ALIASES:
        return CATEGORY_ALIASES[cat_lower]
    for canon in CATEGORIES:
        if canon.lower() == cat_lower:
            return canon
    return None


def validate_version(version: str) -> bool:
    """Return True if version string is valid."""
    return bool(VERSION_PATTERN.match(version.strip()))


def validate_category(category: str) -> bool:
    """Return True if category is valid (with alias support)."""
    return _normalize_category(category) is not None


# ─── DISPLAY HELPERS ──────────────────────────────────────────────────────────


def _print_release_summary(release: dict) -> None:
    version = release.get("version", "?")
    title = release.get("title", "")
    status = release.get("status", "?")
    entries = release.get("entries", [])
    date = release.get("published_at") or release.get("created_at", "")[:10]

    header = f"  {version}"
    if title:
        header += f" - {title}"
    print(header)
    print(f"  Status: {status}  |  Entries: {len(entries)}  |  Date: {date}")


def _print_entries(entries: list, verbose: bool = False) -> None:
    if not entries:
        print("  (no entries)")
        return

    by_cat = {cat: [] for cat in CATEGORIES}
    for e in entries:
        cat = e.get("category", "Changed")
        if cat in by_cat:
            by_cat[cat].append(e)

    for cat in CATEGORIES:
        cat_entries = by_cat[cat]
        if not cat_entries:
            continue
        icon = CATEGORY_ICONS.get(cat, "[???]")
        print(f"\n  {icon} {cat}")
        for e in cat_entries:
            entry_id = e["id"][:6]
            text = e["text"]
            if verbose:
                print(f"    [{entry_id}] {text}")
            else:
                print(f"    - {text}")


# ─── CLI COMMANDS ─────────────────────────────────────────────────────────────


def cmd_new(args) -> int:
    pn = PatchNotes(project=args.project)
    try:
        title = " ".join(args.title) if args.title else ""
        release = pn.new_release(args.version, title)
        print(f"[OK] Draft created: {release['version']}", end="")
        if release.get("title"):
            print(f" - {release['title']}", end="")
        print()
        print(f"     Use 'patchnotes add <category> <text>' to add entries.")
        return 0
    except ValueError as e:
        print(f"[ERROR] {e}")
        return 1


def cmd_add(args) -> int:
    pn = PatchNotes(project=args.project)
    text = " ".join(args.text)
    try:
        entry = pn.add_entry(args.category, text)
        cat = entry["category"]
        icon = CATEGORY_ICONS.get(cat, "[???]")
        print(f"[OK] Entry added [{entry['id'][:6]}] {icon} {cat}: {entry['text']}")
        return 0
    except ValueError as e:
        print(f"[ERROR] {e}")
        return 1


def cmd_list(args) -> int:
    pn = PatchNotes(project=args.project)
    version = getattr(args, "version", None)

    if version:
        release = pn.get_release(version)
        if not release:
            print(f"[ERROR] Version '{version}' not found.")
            return 1
        print(f"\n  Release: {release['version']}", end="")
        if release.get("title"):
            print(f" - {release['title']}", end="")
        print()
        _print_entries(release.get("entries", []), verbose=True)
    else:
        draft = pn.get_draft()
        if not draft:
            status = pn.status()
            latest = status.get("latest")
            print("[!] No active draft.")
            if latest:
                print(f"    Latest published: {latest}")
            print("    Create one: patchnotes new <version>")
            return 0
        print(f"\n  Draft: {draft['version']}", end="")
        if draft.get("title"):
            print(f" - {draft['title']}", end="")
        print()
        _print_entries(draft.get("entries", []), verbose=True)
        print()
    return 0


def cmd_delete(args) -> int:
    pn = PatchNotes(project=args.project)
    try:
        removed = pn.delete_entry(args.id)
        if removed:
            print(f"[OK] Entry '{args.id}' deleted.")
        else:
            print(f"[!] No entry found matching '{args.id}'.")
        return 0
    except ValueError as e:
        print(f"[ERROR] {e}")
        return 1


def cmd_publish(args) -> int:
    pn = PatchNotes(project=args.project)
    try:
        release = pn.publish()
        print(f"[OK] Published: {release['version']}", end="")
        if release.get("title"):
            print(f" - {release['title']}", end="")
        print()
        entries = release.get("entries", [])
        print(f"     {len(entries)} entr{'y' if len(entries) == 1 else 'ies'} published.")
        print(f"     Export: patchnotes export {release['version']} --format discord")
        return 0
    except ValueError as e:
        print(f"[ERROR] {e}")
        return 1


def cmd_discard(args) -> int:
    pn = PatchNotes(project=args.project)
    draft = pn.get_draft()
    if not draft:
        print("[!] No draft to discard.")
        return 0
    print(f"[!] Discarding draft: {draft['version']} ({len(draft['entries'])} entries)")
    confirm = getattr(args, "yes", False)
    if not confirm:
        print("    Pass --yes to confirm.")
        return 1
    pn.discard_draft()
    print("[OK] Draft discarded.")
    return 0


def cmd_export(args) -> int:
    pn = PatchNotes(project=args.project)
    version = getattr(args, "version", None)
    fmt = getattr(args, "format", "markdown")

    try:
        output = pn.export(version=version, fmt=fmt)
    except ValueError as e:
        print(f"[ERROR] {e}")
        return 1

    out_file = getattr(args, "output", None)
    if out_file:
        try:
            Path(out_file).write_text(output, encoding="utf-8")
            print(f"[OK] Exported to {out_file}")
        except OSError as e:
            print(f"[ERROR] Could not write file: {e}")
            return 1
    else:
        print(output, end="")
    return 0


def cmd_history(args) -> int:
    pn = PatchNotes(project=args.project)
    limit = getattr(args, "limit", 10)
    releases = pn.history(limit=limit)

    if not releases:
        print("[!] No published releases yet.")
        return 0

    print(f"\n  Release History ({pn.project}):")
    print(f"  {'─' * 50}")
    for r in releases:
        _print_release_summary(r)
        print()
    return 0


def cmd_status(args) -> int:
    pn = PatchNotes(project=args.project)
    s = pn.status()
    draft = s["draft"]

    print(f"\n  Project: {s['project']}")
    print(f"  {'─' * 40}")

    if draft["version"]:
        print(f"  [DRAFT]    {draft['version']}", end="")
        if draft["title"]:
            print(f" - {draft['title']}", end="")
        print(f"  ({draft['entries']} entr{'y' if draft['entries'] == 1 else 'ies'})")
    else:
        print("  [DRAFT]    (none)")

    print(f"  Published: {s['published_count']} release(s)")
    if s["latest"]:
        print(f"  Latest:    {s['latest']}")
    print()
    return 0


def cmd_projects(args) -> int:
    pn = PatchNotes(project=args.project)
    projects = pn.list_projects()
    if not projects:
        print("[!] No projects found.")
        return 0
    print(f"\n  Projects ({len(projects)}):")
    for p in projects:
        print(f"    - {p}")
    print()
    return 0


def cmd_categories(args) -> int:
    print(f"\n  Entry Categories ({len(CATEGORIES)}):")
    for cat in CATEGORIES:
        icon = CATEGORY_ICONS.get(cat, "[???]")
        print(f"    {icon}  {cat}")
    print()
    print("  Aliases accepted: new/add/added, fix/fixed/bug, change/changed/update,")
    print("  remove/removed/delete, security/sec, perf/performance/speed,")
    print("  known/issues/issue, coming/next/planned")
    print()
    return 0


def cmd_formats(args) -> int:
    print("\n  Export Formats:")
    formats = [
        ("markdown", "Standard markdown changelog block"),
        ("html",     "Self-contained <article> HTML"),
        ("discord",  "Discord-formatted with emoji headers"),
        ("email",    "Plain-text email body with Subject: line"),
        ("text",     "ASCII-art plain text for terminal display"),
        ("json",     "Raw JSON of the full release record"),
    ]
    for fmt, desc in formats:
        print(f"    {fmt:<12}  {desc}")
    print()
    return 0


# ─── CLI SETUP ────────────────────────────────────────────────────────────────


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="patchnotes",
        description="PatchNotes - Human-Curated Release Notes Manager",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  patchnotes new v1.5.0 "Spring Update"    Create new draft
  patchnotes add new "Added dark mode"     Add a New entry
  patchnotes add fixed "Fixed crash"       Add a Fixed entry
  patchnotes list                          Show draft entries
  patchnotes publish                       Publish the draft
  patchnotes export v1.5.0 --format discord   Export to Discord
  patchnotes history                       Show version history
  patchnotes status                        Project status
  patchnotes categories                    List categories
  patchnotes formats                       List export formats

For more information: https://github.com/DonkRonk17/PatchNotes
        """,
    )

    parser.add_argument(
        "--version", action="version",
        version=f"%(prog)s {__version__} | {__tool__} by {__author__}"
    )

    global_opts = argparse.ArgumentParser(add_help=False)
    global_opts.add_argument(
        "--project", "-p",
        default=DEFAULT_PROJECT,
        metavar="NAME",
        help="Project name (default: %(default)s)",
    )

    sub = parser.add_subparsers(dest="command", metavar="COMMAND")
    sub.required = False

    # new
    p_new = sub.add_parser(
        "new", parents=[global_opts],
        help="Create a new draft release",
        description="Create a new draft release for the specified version.",
    )
    p_new.add_argument("version", help="Semantic version (e.g. v1.5.0, 2.0.0-beta)")
    p_new.add_argument("title", nargs="*", help="Optional release title")
    p_new.set_defaults(func=cmd_new)

    # add
    p_add = sub.add_parser(
        "add", parents=[global_opts],
        help="Add an entry to the current draft",
        description="Add a release note entry to the current draft.",
    )
    p_add.add_argument("category", help="Category (new/fixed/changed/removed/security/...)")
    p_add.add_argument("text", nargs="+", help="Entry text")
    p_add.set_defaults(func=cmd_add)

    # list
    p_list = sub.add_parser(
        "list", parents=[global_opts],
        help="List entries in draft or a specific version",
        description="Show entries for the current draft or a specific version.",
    )
    p_list.add_argument("version", nargs="?", help="Version to show (default: draft)")
    p_list.set_defaults(func=cmd_list)

    # delete
    p_del = sub.add_parser(
        "delete", parents=[global_opts],
        help="Delete an entry from the draft",
        description="Remove an entry from the current draft using its ID.",
    )
    p_del.add_argument("id", help="Entry ID (first 6 chars shown in list)")
    p_del.set_defaults(func=cmd_delete)

    # publish
    p_pub = sub.add_parser(
        "publish", parents=[global_opts],
        help="Publish the current draft",
        description="Finalize the current draft and mark it as published.",
    )
    p_pub.set_defaults(func=cmd_publish)

    # discard
    p_dis = sub.add_parser(
        "discard", parents=[global_opts],
        help="Discard the current draft",
        description="Permanently delete the current draft (requires --yes).",
    )
    p_dis.add_argument("--yes", action="store_true", help="Confirm discard")
    p_dis.set_defaults(func=cmd_discard)

    # export
    p_exp = sub.add_parser(
        "export", parents=[global_opts],
        help="Export release notes to a format",
        description="Export a published release or the current draft.",
    )
    p_exp.add_argument("version", nargs="?", help="Version to export (default: draft)")
    p_exp.add_argument(
        "--format", "-f",
        default="markdown",
        choices=["markdown", "md", "html", "discord", "email", "text", "txt", "json"],
        help="Output format (default: markdown)",
    )
    p_exp.add_argument("--output", "-o", metavar="FILE", help="Write output to file")
    p_exp.set_defaults(func=cmd_export)

    # history
    p_hist = sub.add_parser(
        "history", parents=[global_opts],
        help="Show published release history",
        description="List published releases, newest first.",
    )
    p_hist.add_argument(
        "--limit", "-n", type=int, default=10, metavar="N",
        help="Max releases to show (default: 10)"
    )
    p_hist.set_defaults(func=cmd_history)

    # status
    p_stat = sub.add_parser(
        "status", parents=[global_opts],
        help="Show project status",
        description="Show draft state and release summary for a project.",
    )
    p_stat.set_defaults(func=cmd_status)

    # projects
    p_proj = sub.add_parser(
        "projects", parents=[global_opts],
        help="List all projects",
        description="List all projects that have release notes.",
    )
    p_proj.set_defaults(func=cmd_projects)

    # categories
    p_cats = sub.add_parser(
        "categories", parents=[global_opts],
        help="List valid entry categories",
        description="Show all valid entry categories and their aliases.",
    )
    p_cats.set_defaults(func=cmd_categories)

    # formats
    p_fmts = sub.add_parser(
        "formats", parents=[global_opts],
        help="List valid export formats",
        description="Show all available export formats.",
    )
    p_fmts.set_defaults(func=cmd_formats)

    return parser


def main() -> int:
    """CLI entry point."""
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except AttributeError:
            pass

    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    if hasattr(args, "func"):
        return args.func(args)

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
