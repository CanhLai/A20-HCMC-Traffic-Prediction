"""Hai kiểm tra đường bàn giao thực của TV1, tách hẳn tệp nhãn kiểm cuối."""

import json
import shutil
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path

from tv1_data.generate import generate
from tv2_ai.smoke_pilot import load_development, smoke


class PilotSmokeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.dev = root / "dev"
        self.dev.mkdir()
        generate(root / "data", seed=120)
        for name in ("edges.csv", "development.csv", "manifest.json"):
            shutil.copyfile(root / "data" / name, self.dev / name)

    def test_fit_with_only_development_handoff(self):
        result = smoke(self.dev)
        self.assertFalse((self.dev / "traversals.csv").exists())
        self.assertEqual(result["train_shape"], [336, 8])
        self.assertEqual(result["val_requests"], {"motorcycle": 12, "passenger": 12})
        for model in ("B0", "tree"):
            self.assertEqual(result["models"][model]["rows"], 144)

    def test_holdout_in_export_refused_even_with_updated_hash(self):
        csv = self.dev / "development.csv"
        csv.write_bytes(csv.read_bytes().replace(b",train,", b",test_time,", 1))
        manifest = self.dev / "manifest.json"
        data = json.loads(manifest.read_text(encoding="utf-8"))
        data["sha256"][csv.name] = sha256(csv.read_bytes()).hexdigest()
        manifest.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "split"):
            load_development(self.dev)
