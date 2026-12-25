"""Replay only the example files. All edits take place in a temporary copy."""
from datetime import date
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
try:
    import work_queue
finally:
    sys.path.pop(0)


class QueueTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / "example"
        shutil.copytree(ROOT / "examples", self.root)
        self.folder = self.root / "operations/field-guide"
        self.index = self.root / "operations/queue.json"

    def edit(self, path, modify):
        value = json.loads(path.read_text(encoding="utf-8"))
        modify(value)
        path.write_text(json.dumps(value), encoding="utf-8")

    def first(self):
        return work_queue.build_queue(self.root)["items"][0]

    def test_example_queue_reports_review_without_implying_submission(self):
        rows = work_queue.build_queue(self.root)["items"]
        self.assertEqual([row["state"] for row in rows], ["ready_to_submit", "in_progress"])
        self.assertEqual(rows[0]["timing"], "today")
        self.assertIn("editor", rows[0]["next"])
        self.assertIsNone(rows[1]["last_check"])

    def test_date_override_leaves_record_unmodified(self):
        rows = work_queue.build_queue(self.root, date(2025, 3, 15))["items"]
        self.assertEqual(rows[0]["timing"], "overdue")
        self.assertEqual(self.first()["timing"], "today")

    def test_edited_result_gets_no_ready_label(self):
        (self.folder / "guide.md").write_text("Revised", encoding="utf-8")
        self.assertEqual(self.first(), {"entry": 1, "state": "recheck"})

    def test_source_change_triggers_review_before_reuse(self):
        (self.folder / "brief.md").write_text("New instructions", encoding="utf-8")
        self.assertEqual(self.first()["state"], "recheck")

    def test_changed_next_step_invalidates_handoff(self):
        self.edit(self.folder / "task.json", lambda obj: obj.update(next_actions=["Something else"]))
        self.assertEqual(self.first()["state"], "recheck")

    def test_old_or_unrelated_note_cannot_override_task(self):
        self.edit(self.folder / "handoff.json", lambda obj: obj.update(task_id="different"))
        self.assertEqual(self.first()["state"], "recheck")

    def test_missing_evidence_only_marks_one_item(self):
        (self.folder / "review.json").unlink()
        rows = work_queue.build_queue(self.root)["items"]
        self.assertEqual([row["state"] for row in rows], ["recheck", "in_progress"])

    def test_append_to_history_requires_a_fresh_handoff(self):
        self.edit(self.folder / "events.json", lambda obj: obj["events"].append(obj["events"][0]))
        self.assertEqual(self.first()["state"], "recheck")

    def test_reject_out_of_scope_reference(self):
        self.edit(self.index, lambda obj: obj["items"][0].update(context="../other.json"))
        self.assertEqual(self.first()["state"], "recheck")

    def test_duplicate_ids_cannot_be_counted_twice(self):
        self.edit(self.index, lambda obj: obj["items"].append(obj["items"][0]))
        self.assertEqual(work_queue.build_queue(self.root)["items"][-1]["state"], "recheck")

    def test_cli_renders_current_data_and_fails_on_stale_data(self):
        cmd = [sys.executable, "-B", str(ROOT / "tools/work_queue.py"), "--root", str(self.root), "--json"]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout), work_queue.build_queue(self.root))
        (self.folder / "guide.md").write_text("Different", encoding="utf-8")
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("ready_to_submit", result.stdout)
        self.assertNotIn("Different", result.stdout)


if __name__ == "__main__":
    unittest.main()
