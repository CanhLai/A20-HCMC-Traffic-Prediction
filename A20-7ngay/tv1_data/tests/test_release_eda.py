"""Regression checks for the separate A/B and development-only handoffs."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tv1_data.eda import summarize
from tv1_data.generate import digest, generate
from tv1_data.qa import audit


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.full = self.root / "full"
        generate(self.full, seed=120, full=True)
        for name in ("development.csv", "manifest.json"):
            shutil.copyfile(self.full / name, self.root / name)

    def test_ab_release_and_development_only(self):
        self.assertEqual(audit(self.full)["status"], "PASS_SYNTHETIC_RELEASE")
        self.assertFalse((self.root / "traversals.csv").exists())
        report = summarize(self.root)
        self.assertEqual((report["rows"], report["groups"]), (3528, 36))
        self.assertEqual(report["artifacts"]["eda_hourly.csv"],
                         "3e63913154022c05fccd1c457913afeb535934cc482141283a0560e386a72232")

    def test_eda_rejects_corruption_and_unexpected_splits(self):
        data = self.root / "development.csv"
        data.write_bytes(data.read_bytes().replace(b",train,", b",stress,", 1))
        with self.assertRaisesRegex(ValueError, "checksum"):
            summarize(self.root)
        path = self.root / "manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        manifest["sha256"]["development.csv"] = digest(data)
        path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unexpected split"):
            summarize(self.root)
