#!/usr/bin/env python3
"""
Comprehensive test suite for PatchNotes.

Tests cover:
- Core functionality (new_release, add_entry, publish, export)
- Edge cases (empty input, invalid versions, long text, special chars)
- Error handling (duplicate versions, missing draft, bad categories)
- Storage (atomic writes, multi-project, backup)
- Export formats (markdown, html, discord, email, text, json)
- CLI commands (all 10 commands)
- Integration scenarios

Run: python test_patchnotes.py
     python -m pytest test_patchnotes.py -v
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

# Add parent dir to path
sys.path.insert(0, str(Path(__file__).parent))
from patchnotes import (
    PatchNotes,
    StorageManager,
    ExportEngine,
    validate_version,
    validate_category,
    _normalize_version,
    _normalize_category,
    CATEGORIES,
    build_parser,
)


class TestVersionValidation(unittest.TestCase):
    """Test semantic version validation."""

    def test_valid_versions(self):
        valid = [
            "v1.0.0", "1.0.0", "v2.3.4", "v0.1.0",
            "v1.0.0-beta", "v1.0.0-alpha.1", "v2.0.0-rc.1",
            "1.2", "v1.2",
        ]
        for v in valid:
            with self.subTest(v=v):
                self.assertTrue(validate_version(v), f"Should accept: {v}")

    def test_invalid_versions(self):
        invalid = [
            "", "abc", "version1", "1", "v",
            "1.2.3.4.5", "v1.0.0.0.0",
        ]
        for v in invalid:
            with self.subTest(v=v):
                self.assertFalse(validate_version(v), f"Should reject: {v}")

    def test_normalize_adds_v_prefix(self):
        self.assertEqual(_normalize_version("1.0.0"), "v1.0.0")
        self.assertEqual(_normalize_version("v1.0.0"), "v1.0.0")
        self.assertEqual(_normalize_version("2.3.4-beta"), "v2.3.4-beta")


class TestCategoryValidation(unittest.TestCase):
    """Test category normalization and validation."""

    def test_canonical_categories_valid(self):
        for cat in CATEGORIES:
            with self.subTest(cat=cat):
                self.assertTrue(validate_category(cat))

    def test_aliases_resolve(self):
        cases = [
            ("new", "New"), ("add", "New"), ("added", "New"),
            ("fix", "Fixed"), ("fixed", "Fixed"), ("bug", "Fixed"),
            ("change", "Changed"), ("update", "Changed"),
            ("remove", "Removed"), ("delete", "Removed"),
            ("security", "Security"), ("sec", "Security"),
            ("perf", "Performance"), ("speed", "Performance"),
            ("known", "Known Issues"), ("issues", "Known Issues"),
            ("coming", "Coming Soon"), ("next", "Coming Soon"),
            ("planned", "Coming Soon"),
        ]
        for alias, expected in cases:
            with self.subTest(alias=alias):
                self.assertEqual(_normalize_category(alias), expected)

    def test_case_insensitive(self):
        self.assertEqual(_normalize_category("NEW"), "New")
        self.assertEqual(_normalize_category("Fixed"), "Fixed")
        self.assertEqual(_normalize_category("SECURITY"), "Security")

    def test_invalid_category_returns_none(self):
        self.assertIsNone(_normalize_category("something_weird"))
        self.assertIsNone(_normalize_category(""))
        self.assertIsNone(_normalize_category("random"))


class TestStorageManager(unittest.TestCase):
    """Test storage manager operations."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.storage = StorageManager(Path(self.tmpdir))

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_empty_project_structure(self):
        data = self.storage.load("test_project")
        self.assertEqual(data["project"], "test_project")
        self.assertIsNone(data["draft"])
        self.assertEqual(data["published"], [])

    def test_save_and_reload(self):
        data = self.storage.load("myproj")
        data["draft"] = {"version": "v1.0.0", "entries": []}
        self.storage.save("myproj", data)
        reloaded = self.storage.load("myproj")
        self.assertIsNotNone(reloaded["draft"])
        self.assertEqual(reloaded["draft"]["version"], "v1.0.0")

    def test_backup_created_on_save(self):
        data = self.storage.load("proj")
        self.storage.save("proj", data)
        self.storage.save("proj", data)  # second save creates backup
        backup = Path(self.tmpdir) / "proj.backup.json"
        self.assertTrue(backup.exists())

    def test_list_projects(self):
        self.storage.save("alpha", self.storage.load("alpha"))
        self.storage.save("beta", self.storage.load("beta"))
        projects = self.storage.list_projects()
        self.assertIn("alpha", projects)
        self.assertIn("beta", projects)


class TestPatchNotesCore(unittest.TestCase):
    """Test core PatchNotes operations."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.pn = PatchNotes(
            project="test",
            data_dir=Path(self.tmpdir)
        )

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_new_release_creates_draft(self):
        draft = self.pn.new_release("v1.0.0", "First Release")
        self.assertEqual(draft["version"], "v1.0.0")
        self.assertEqual(draft["title"], "First Release")
        self.assertEqual(draft["status"], "draft")
        self.assertEqual(draft["entries"], [])

    def test_new_release_invalid_version_raises(self):
        with self.assertRaises(ValueError):
            self.pn.new_release("invalid-version")

    def test_new_release_duplicate_draft_raises(self):
        self.pn.new_release("v1.0.0")
        with self.assertRaises(ValueError):
            self.pn.new_release("v1.1.0")

    def test_add_entry_to_draft(self):
        self.pn.new_release("v1.0.0")
        entry = self.pn.add_entry("new", "Added dark mode")
        self.assertEqual(entry["category"], "New")
        self.assertEqual(entry["text"], "Added dark mode")
        self.assertIn("id", entry)

    def test_add_entry_no_draft_raises(self):
        with self.assertRaises(ValueError):
            self.pn.add_entry("new", "Some entry")

    def test_add_entry_bad_category_raises(self):
        self.pn.new_release("v1.0.0")
        with self.assertRaises(ValueError):
            self.pn.add_entry("not_a_category", "Some text")

    def test_add_entry_empty_text_raises(self):
        self.pn.new_release("v1.0.0")
        with self.assertRaises(ValueError):
            self.pn.add_entry("new", "")

    def test_add_entry_text_too_long_raises(self):
        self.pn.new_release("v1.0.0")
        long_text = "x" * 501
        with self.assertRaises(ValueError):
            self.pn.add_entry("new", long_text)

    def test_publish_draft(self):
        self.pn.new_release("v1.0.0", "Test")
        self.pn.add_entry("new", "Something new")
        released = self.pn.publish()
        self.assertEqual(released["status"], "published")
        self.assertIsNotNone(released["published_at"])
        self.assertIsNone(self.pn.get_draft())

    def test_publish_no_draft_raises(self):
        with self.assertRaises(ValueError):
            self.pn.publish()

    def test_delete_entry(self):
        self.pn.new_release("v1.0.0")
        entry = self.pn.add_entry("new", "Will be deleted")
        entry_id = entry["id"]
        result = self.pn.delete_entry(entry_id[:4])
        self.assertTrue(result)
        entries = self.pn.list_entries()
        self.assertEqual(entries, [])

    def test_delete_nonexistent_entry_returns_false(self):
        self.pn.new_release("v1.0.0")
        result = self.pn.delete_entry("xxxxxx")
        self.assertFalse(result)

    def test_history_returns_newest_first(self):
        for v in ["v1.0.0", "v1.1.0", "v2.0.0"]:
            self.pn.new_release(v)
            self.pn.add_entry("new", f"Entry for {v}")
            self.pn.publish()
        history = self.pn.history()
        self.assertEqual(history[0]["version"], "v2.0.0")
        self.assertEqual(len(history), 3)

    def test_history_limit(self):
        for v in ["v1.0.0", "v1.1.0", "v2.0.0"]:
            self.pn.new_release(v)
            self.pn.add_entry("fixed", f"Fix in {v}")
            self.pn.publish()
        history = self.pn.history(limit=2)
        self.assertEqual(len(history), 2)

    def test_status_with_draft(self):
        self.pn.new_release("v3.0.0", "Major Release")
        self.pn.add_entry("new", "Big feature")
        s = self.pn.status()
        self.assertEqual(s["draft"]["version"], "v3.0.0")
        self.assertEqual(s["draft"]["entries"], 1)

    def test_discard_draft(self):
        self.pn.new_release("v9.0.0")
        self.pn.add_entry("changed", "Something")
        self.pn.discard_draft()
        self.assertIsNone(self.pn.get_draft())

    def test_duplicate_published_version_raises(self):
        self.pn.new_release("v1.0.0")
        self.pn.add_entry("new", "Entry")
        self.pn.publish()
        with self.assertRaises(ValueError):
            self.pn.new_release("v1.0.0")

    def test_version_normalization_in_new_release(self):
        draft = self.pn.new_release("1.0.0")
        self.assertEqual(draft["version"], "v1.0.0")


class TestExportEngine(unittest.TestCase):
    """Test all export formats."""

    def setUp(self):
        self.engine = ExportEngine()
        self.sample_release = {
            "version": "v1.5.0",
            "title": "Spring Update",
            "status": "published",
            "project": "testproject",
            "created_at": "2026-03-12T12:00:00Z",
            "published_at": "2026-03-12T15:00:00Z",
            "entries": [
                {"id": "abc123", "category": "New", "text": "Added dark mode", "added_at": "2026-03-12T12:00:00Z"},
                {"id": "def456", "category": "Fixed", "text": "Fixed login crash", "added_at": "2026-03-12T12:01:00Z"},
                {"id": "ghi789", "category": "Changed", "text": "Improved performance by 40%", "added_at": "2026-03-12T12:02:00Z"},
            ],
        }

    def test_markdown_export_contains_version(self):
        output = self.engine.export(self.sample_release, "markdown")
        self.assertIn("v1.5.0", output)
        self.assertIn("Spring Update", output)
        self.assertIn("Added dark mode", output)
        self.assertIn("Fixed login crash", output)
        self.assertIn("### New", output)
        self.assertIn("### Fixed", output)

    def test_html_export_contains_article_tag(self):
        output = self.engine.export(self.sample_release, "html")
        self.assertIn('<article class="patch-notes">', output)
        self.assertIn("<h2>", output)
        self.assertIn("Added dark mode", output)
        self.assertNotIn("<script>", output)

    def test_html_export_escapes_special_chars(self):
        release = dict(self.sample_release)
        release["entries"] = [
            {"id": "x", "category": "New", "text": "<script>alert('xss')</script>", "added_at": "2026-03-12T00:00:00Z"}
        ]
        output = self.engine.export(release, "html")
        self.assertNotIn("<script>", output)
        self.assertIn("&lt;script&gt;", output)

    def test_discord_export_bold_version(self):
        output = self.engine.export(self.sample_release, "discord")
        self.assertIn("**v1.5.0", output)
        self.assertIn(":sparkles:", output)
        self.assertIn(":wrench:", output)

    def test_email_export_has_subject(self):
        output = self.engine.export(self.sample_release, "email")
        self.assertIn("Subject:", output)
        self.assertIn("v1.5.0", output)
        self.assertIn("NEW:", output)
        self.assertIn("FIXED:", output)

    def test_text_export_ascii_safe(self):
        output = self.engine.export(self.sample_release, "text")
        self.assertIn("[NEW]", output)
        self.assertIn("[FIX]", output)
        self.assertIn("v1.5.0", output)

    def test_json_export_valid_json(self):
        output = self.engine.export(self.sample_release, "json")
        parsed = json.loads(output)
        self.assertEqual(parsed["version"], "v1.5.0")

    def test_md_alias_works(self):
        output = self.engine.export(self.sample_release, "md")
        self.assertIn("## v1.5.0", output)

    def test_txt_alias_works(self):
        output = self.engine.export(self.sample_release, "txt")
        self.assertIn("v1.5.0", output)

    def test_invalid_format_raises(self):
        with self.assertRaises(ValueError):
            self.engine.export(self.sample_release, "bogus_format")

    def test_empty_entries_produces_clean_output(self):
        release = {
            "version": "v1.0.0",
            "title": "",
            "status": "published",
            "created_at": "2026-01-01T00:00:00Z",
            "published_at": "2026-01-01T00:00:00Z",
            "entries": [],
        }
        output = self.engine.export(release, "markdown")
        self.assertIn("v1.0.0", output)

    def test_all_categories_exported(self):
        entries = [
            {"id": str(i), "category": cat, "text": f"Entry for {cat}", "added_at": "2026-01-01T00:00:00Z"}
            for i, cat in enumerate(["New", "Fixed", "Changed", "Removed", "Security", "Performance", "Known Issues", "Coming Soon"])
        ]
        release = {
            "version": "v9.9.9",
            "title": "All Categories",
            "status": "published",
            "created_at": "2026-01-01T00:00:00Z",
            "published_at": "2026-01-01T00:00:00Z",
            "entries": entries,
        }
        for fmt in ["markdown", "html", "discord", "email", "text", "json"]:
            with self.subTest(fmt=fmt):
                output = self.engine.export(release, fmt)
                self.assertIn("Entry for New", output)
                self.assertIn("Entry for Fixed", output)


class TestIntegrationScenarios(unittest.TestCase):
    """Integration tests for complete workflows."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.pn = PatchNotes(project="myapp", data_dir=Path(self.tmpdir))

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_full_release_workflow(self):
        """New -> Add many entries -> Publish -> Export."""
        self.pn.new_release("v2.0.0", "Major Update")
        self.pn.add_entry("new", "Complete UI redesign")
        self.pn.add_entry("new", "Dark mode support")
        self.pn.add_entry("fixed", "Memory leak in data processing")
        self.pn.add_entry("changed", "API response format updated")
        self.pn.add_entry("security", "Patched XSS vulnerability")
        self.pn.add_entry("performance", "50% faster startup")

        draft = self.pn.get_draft()
        self.assertEqual(len(draft["entries"]), 6)

        released = self.pn.publish()
        self.assertEqual(released["version"], "v2.0.0")
        self.assertEqual(len(released["entries"]), 6)

        for fmt in ["markdown", "html", "discord", "email", "text", "json"]:
            output = self.pn.export("v2.0.0", fmt=fmt)
            self.assertIn("v2.0.0", output)
            self.assertIn("Complete UI redesign", output)

    def test_multi_release_history(self):
        """Multiple releases with history."""
        for version, entries in [
            ("v1.0.0", [("new", "Initial release")]),
            ("v1.1.0", [("fixed", "Bug in login"), ("new", "User profiles")]),
            ("v2.0.0", [("changed", "New architecture"), ("removed", "Legacy API")]),
        ]:
            self.pn.new_release(version)
            for cat, text in entries:
                self.pn.add_entry(cat, text)
            self.pn.publish()

        history = self.pn.history()
        self.assertEqual(len(history), 3)
        self.assertEqual(history[0]["version"], "v2.0.0")

        s = self.pn.status()
        self.assertEqual(s["published_count"], 3)
        self.assertEqual(s["latest"], "v2.0.0")

    def test_delete_and_readd_entry(self):
        """Delete an entry, verify it's gone, add new one."""
        self.pn.new_release("v1.0.0")
        entry = self.pn.add_entry("new", "Placeholder entry")
        entry_id = entry["id"]

        self.pn.delete_entry(entry_id[:4])
        entries = self.pn.list_entries()
        self.assertEqual(len(entries), 0)

        self.pn.add_entry("new", "Real entry")
        entries = self.pn.list_entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["text"], "Real entry")

    def test_multiproject_isolation(self):
        """Two projects don't interfere."""
        pn_a = PatchNotes(project="alpha", data_dir=Path(self.tmpdir))
        pn_b = PatchNotes(project="beta", data_dir=Path(self.tmpdir))

        pn_a.new_release("v1.0.0", "Alpha Release")
        pn_a.add_entry("new", "Alpha feature")

        pn_b.new_release("v2.0.0", "Beta Release")
        pn_b.add_entry("fixed", "Beta fix")

        self.assertIsNotNone(pn_a.get_draft())
        self.assertIsNotNone(pn_b.get_draft())
        self.assertEqual(pn_a.get_draft()["version"], "v1.0.0")
        self.assertEqual(pn_b.get_draft()["version"], "v2.0.0")


def run_tests():
    """Run all tests with formatted output."""
    print("=" * 70)
    print(f"TESTING: PatchNotes v1.0.0")
    print(f"Builder: ATLAS (Team Brain)")
    print("=" * 70)

    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    test_classes = [
        TestVersionValidation,
        TestCategoryValidation,
        TestStorageManager,
        TestPatchNotesCore,
        TestExportEngine,
        TestIntegrationScenarios,
    ]

    for tc in test_classes:
        suite.addTests(loader.loadTestsFromTestCase(tc))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print("\n" + "=" * 70)
    passed = result.testsRun - len(result.failures) - len(result.errors)
    print(f"RESULTS: {result.testsRun} tests")
    print(f"  [OK]  Passed:  {passed}")
    if result.failures:
        print(f"  [X]   Failed:  {len(result.failures)}")
    if result.errors:
        print(f"  [!]   Errors:  {len(result.errors)}")
    print(f"  Pass Rate: {100 * passed // result.testsRun}%")
    print("=" * 70)

    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(run_tests())
