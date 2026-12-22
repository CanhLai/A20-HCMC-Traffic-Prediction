import copy
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path

from tv1_data.audit_probe import audit_probe
from tv1_data.generate import HERE, digest, generate, network, simulate, speed_kmh, validate_config
from tv1_data.qa import audit


class DataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.cfg = json.loads((HERE / "config.json").read_text())

    def test_pilot_schema_and_reproducibility(self):
        a, b = self.root / "a", self.root / "b"
        generate(a)
        generate(b)
        for path in a.iterdir():
            self.assertEqual(path.read_bytes(), (b / path.name).read_bytes(), path.name)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(audit(a)["status"], "PASS_SYNTHETIC_PILOT")
        generate(b, seed=121)
        self.assertNotEqual(digest(a / "traversals.csv"), digest(b / "traversals.csv"))
        self.assertEqual(digest(a / "edges.csv"), digest(b / "edges.csv"))

    def test_hash_tampering_rejected(self):
        generate(self.root)
        with (self.root / "development.csv").open("a") as stream:
            stream.write("\n")
        with redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "Hash mismatch"):
            audit(self.root)

    def test_date_leakage_rejected(self):
        generate(self.root)
        path = self.root / "traversals.csv"
        text = path.read_text()
        path.write_text(text.replace(",train,", ",val,", 1))
        with redirect_stdout(io.StringIO()), self.assertRaises(AssertionError):
            audit(self.root)

    def test_constant_speed_has_hand_calculable_labels(self):
        cfg = copy.deepcopy(self.cfg)
        cfg["free_speed_kmh"] = {"motorcycle": 36., "passenger": 36.}
        edge = dict(length_m=100., area="A", edge_id="A:test")
        now = datetime.fromisoformat("2026-01-05T12:01:00+07:00")
        speed = speed_kmh(edge, "motorcycle", now, 120, cfg)
        travel, heavy = simulate(edge, "motorcycle", now, 120, cfg)
        self.assertAlmostEqual(travel, 360 / speed, places=5)
        self.assertEqual(heavy, 0.)

    def test_boundary_integration_and_heavy_seconds(self):
        edge = dict(length_m=200., area="A", edge_id="A:test")
        now = datetime.fromisoformat("2026-01-05T07:29:59+07:00")
        speed1 = speed_kmh(edge, "motorcycle", now, 120, self.cfg, True)
        after = datetime.fromisoformat("2026-01-05T07:30:00+07:00")
        speed2 = speed_kmh(edge, "motorcycle", after, 120, self.cfg, True)
        expected = 1 + (200 - speed1 / 3.6) / (speed2 / 3.6)
        travel, heavy = simulate(edge, "motorcycle", now, 120, self.cfg, True)
        # This distance remains inside the second bin.
        self.assertLess(expected, 301)
        self.assertAlmostEqual(travel, expected, places=5)
        self.assertEqual(travel, heavy)

    def test_shared_edge_state_is_independent_of_call_order(self):
        edges, _, routes = network("test")
        self.assertEqual(routes["A"]["R0"][0], routes["A"]["R1"][0])
        edge = edges[routes["A"]["R0"][0]]
        now = datetime.fromisoformat("2026-01-05T07:30:00+07:00")
        first = simulate(edge, "passenger", now, 120, self.cfg)
        simulate(edges["B:j>v"], "motorcycle", now, 120, self.cfg)
        self.assertEqual(first, simulate(edge, "passenger", now, 120, self.cfg))

    def test_probe_fixture_is_not_verified_and_mode_cannot_be_relabelled(self):
        path = HERE.parent / "sample/route_geometry_fixture.json"
        report = audit_probe(path)
        self.assertEqual(report["source_kind"], "fixture")
        self.assertEqual(report["status"], "PASS_CONTRACT_ONLY")
        self.assertTrue(all(c["missing_pct"] == 100 for c in report["optional_coverage"].values()))
        other = "passenger" if report["mode"] == "motorcycle" else "motorcycle"
        with self.assertRaises(ValueError):
            audit_probe(path, other)

    def test_invalid_config_rejected(self):
        for key, value in (("state_bin_seconds", 0), ("departure_minutes", [450, 450])):
            cfg = copy.deepcopy(self.cfg)
            cfg[key] = value
            with self.assertRaises(ValueError):
                validate_config(cfg)


if __name__ == "__main__":
    unittest.main()
