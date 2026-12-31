import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from shared.contract import feature_keys
from tv1_data.generate import digest, generate, save_json
from tv1_data.phase3 import evaluate, validate_lock


class Phase3Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.data = self.root / 'data'
        generate(self.data)
        self.adapter = self.root / 'adapter.py'
        # A test double, never a reported model or holdout benchmark.
        self.adapter.write_text('def load_estimators(root):\n'
                                '    return {"model": lambda f: (f["length_m"]/10, 0),\n'
                                '            "baseline": lambda f: (f["length_m"]/5, 0)}\n')
        self.lock_path = self.root / 'lock.json'
        self.lock = {'schema': 'DK7.2', 'feature_profile': 'geometry_core',
                     'feature_order': list(feature_keys()), 'approved_by': 'unit-test-only',
                     'locked_at': '2026-01-01T00:00:00+07:00', 'holdouts_used_for_selection': False,
                     'dataset_manifest_sha256': digest(self.data / 'manifest.json'),
                     'adapter': 'adapter.py', 'files': {'adapter.py': digest(self.adapter)}}
        save_json(self.lock_path, self.lock)

    def test_missing_lock_does_not_read_holdout(self):
        with patch('tv1_data.phase3.read_rows', side_effect=AssertionError('Holdout opened')):
            with self.assertRaises(FileNotFoundError):
                evaluate(self.data, self.root / 'absent.json', self.root / 'out')

    def test_lock_rejects_wrong_provenance(self):
        for key, value in [('holdouts_used_for_selection', True),
                           ('dataset_manifest_sha256', 'bad'), ('feature_order', []),
                           ('approved_by', ''), ('locked_at', '2999-01-01T00:00:00+07:00')]:
            with self.subTest(key=key):
                save_json(self.lock_path, dict(self.lock, **{key: value}))
                with self.assertRaises(ValueError):
                    validate_lock(self.data, self.lock_path)

    def test_artifact_tampering_rejected_before_loading(self):
        self.adapter.write_text('raise AssertionError("must not load")')
        with self.assertRaisesRegex(ValueError, 'Hash mismatch'):
            evaluate(self.data, self.lock_path, self.root / 'out')

    def test_dataset_tampering_rejected(self):
        with (self.data / 'traversals.csv').open('a') as stream:
            stream.write('\n')
        with self.assertRaisesRegex(ValueError, 'Hash mismatch'):
            evaluate(self.data, self.lock_path, self.root / 'out')

    def test_split_counts_metrics_and_trace(self):
        out = self.root / 'out'
        report = evaluate(self.data, self.lock_path, out)
        for split in ('test_time', 'test_area'):
            s = report['splits'][split]
            self.assertEqual((s['rows'], s['days'], s['routes'], s['pairs']), (168, 2, 48, 24))
        predictions = json.loads((out / 'predictions.json').read_text())
        subset = [r for r in predictions if r['split'] == 'test_area']
        expected = sum(abs(r['model']['travel_s'] - r['observed']['travel_s']) for r in subset) / 48
        self.assertAlmostEqual(report['splits']['test_area']['metrics']['all']['model']['travel_s']['mae_s'], expected)
        trace = json.loads((out / 'row_to_prediction.json').read_text())['test_time']
        self.assertEqual(len(trace['first_edge_inference']['feature_values']), 8)
        # Constant speed gives a hand-calculable full-route duration.
        from tv1_data.eda import read_rows
        edges = {r['edge_id']: r for r in read_rows(self.data / 'edges.csv')}
        rows = [r for r in read_rows(self.data / 'traversals.csv')
                if all(r[k] == trace['row'][k] for k in ('split', 'run_id', 'pair_id', 'route_id'))]
        total = sum(float(edges[r['edge_id']]['length_m']) / 10 for r in rows)
        self.assertAlmostEqual(trace['route_result']['model']['travel_s'], total, places=3)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            evaluate(self.data, self.lock_path, out)

    def test_invalid_prediction_is_not_clamped(self):
        self.adapter.write_text('def load_estimators(root):\n'
                                '    return {"model": lambda f: (1, 2), "baseline": lambda f: (1, 0)}\n')
        self.lock['files']['adapter.py'] = digest(self.adapter)
        save_json(self.lock_path, self.lock)
        with self.assertRaises(ValueError):
            evaluate(self.data, self.lock_path, self.root / 'out')
        self.assertFalse((self.root / 'out').exists())


if __name__ == '__main__':
    unittest.main()
