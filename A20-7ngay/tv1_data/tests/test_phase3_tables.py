"""Regression tests for TV1 publication tables using only the public DK7.2 fixture."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tv1_data import demo_release, phase3, phase3_tables as tables
from tv2_ai import phase03_evaluate as ai


class TableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = ai.run_fixture_dry_run()
        cls.report = ai.aggregate_report(raw)
        cls.reference = raw["val_reference"]

    def setUp(self):
        self.splits = deepcopy(self.report["splits"])
        self.enterContext(patch.object(ai, "evaluate_official_holdout", side_effect=AssertionError))
        self.enterContext(patch.object(ai, "load_holdout_splits", side_effect=AssertionError))

    def render(self):
        return tables.render_tables(self.splits, self.reference, fixture=True)

    def test_fixture_only_all_comparisons_and_private_fields_excluded(self):
        for data in self.splits.values():
            self.assertNotIn("failure_cases", data)
            data["receipt_sha256"] = data["edge"]["tree"]["pair_id"] = "PRIVATE_SENTINEL"
        output = self.render()
        self.assertIn("FIXTURE_ONLY", output)
        self.assertNotIn("PRIVATE_SENTINEL", output)
        self.assertNotIn("sha256", output)
        self.assertNotIn("pair_id", output)
        for name, data in self.splits.items():
            rows = [line for line in output.splitlines() if line.startswith("| " + name + " |")]
            self.assertEqual(len(rows), 4 + 4 + len(data["tree_losses_vs_b0"]))
        self.assertIn("stress = 21", output)

    def test_fixture_cannot_be_reconciled_or_published(self):
        with TemporaryDirectory() as tmp, patch.object(ai, "PRIVATE", Path(tmp)):
            path = ai.LOCK_PATH.with_name("fixture_evaluation_dryrun.json")
            with self.assertRaisesRegex(ValueError, "provenance"):
                phase3.reconcile(path, "0" * 64, summary_md=True)
            with self.assertRaises(ValueError):
                tables.write_summary(self.splits, self.reference, Path(tmp))
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_group_injection_and_missing_family(self):
        groups = self.splits["test_area"]["edge_groups"]
        groups["private | ID"] = groups.pop("R1")
        with self.assertRaisesRegex(ValueError, "Unexpected group"):
            self.render()
        del groups["private | ID"]
        with self.assertRaisesRegex(ValueError, "coverage"):
            self.render()

    def test_v3_route_names_and_coverage_from_geometry_only(self):
        config = ai.read_control(ai.DEFAULT_PHASE02_MANIFEST)["config"]
        edges, paths, _ = demo_release.make_network(config)
        for split in ai.HOLDOUT_SPLITS:
            area = "B" if split == "test_area" else "A"
            sizes = {s: len(ids) for s, ids in paths.items() if edges[ids[0]]["area"] == area}
            n = sum(sizes.values())
            # Artificial counts for other group families. No simulated labels.
            groups = {k: {"tree": {"n": n}} for k in (
                "motorcycle", "hour:other", "day_type:weekday", "peak_regime:off_peak",
                "area:" + area, "metres:150-299", "all_optional_missing")}
            groups.update({s: {"tree": {"n": count}} for s, count in sizes.items()})
            tables._check_groups(groups, split, "edge", n, fixture=False)
            groups.pop("all_optional_missing")
            with self.assertRaisesRegex(ValueError, "coverage"):
                tables._check_groups(groups, split, "edge", n, fixture=False)

    def test_loss_omission_and_metric_substitution(self):
        losses = self.splits["stress"]["tree_losses_vs_b0"]
        loss = losses.pop()
        with self.assertRaisesRegex(ValueError, "loss list"):
            self.render()
        losses.append(dict(loss, tree="private"))
        with self.assertRaisesRegex(ValueError, "loss list"):
            self.render()

    def test_rejects_invalid_numeric_cells_and_unpaired_samples(self):
        block = self.splits["test_time"]["edge"]
        for bad in ("private", float("nan"), float("inf"), True, -1):
            with self.subTest(bad=bad), patch.dict(block["tree"]["travel_s"], mae=bad):
                with self.assertRaisesRegex(ValueError, "metric"):
                    self.render()
        block["B0"]["n"] -= 1
        with self.assertRaisesRegex(ValueError, "Unpaired"):
            self.render()

    def test_rejects_wrong_delta_and_drift(self):
        block = self.splits["test_time"]
        cmp = block["edge"]["tree_vs_b0"]["travel_s"]["mae"]
        with patch.dict(cmp, delta_tree_minus_b0=123456), self.assertRaisesRegex(ValueError, "comparison"):
            self.render()
        block["drift_vs_fixture_val"]["edge"]["tree"]["travel_s"]["mae"]["val"] += 1
        with self.assertRaisesRegex(ValueError, "drift"):
            self.render()

    def test_exclusive_write(self):
        with TemporaryDirectory() as tmp, patch.object(tables, "render_tables", return_value=self.render()):
            folder = Path(tmp)
            tables.write_summary(self.splits, self.reference, folder)
            with self.assertRaises(FileExistsError):
                tables.write_summary(self.splits, self.reference, folder)
            self.assertEqual((folder / "summary.md").read_text(encoding="utf-8"), self.render())


if __name__ == "__main__":
    unittest.main()
