"""Post-lock, route-level holdout evaluation. Standard library only.

The AI owner supplies a frozen adapter exposing load_estimators(artifact_dir),
returning {'model': callable, 'baseline': callable}. Each callable accepts the
shared feature dictionary and returns (travel_s, heavy_s) for one edge.
"""
import argparse
import importlib.util
import json
import math
import platform
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from shared.contract import VERSION, feature_keys, rollout
from tv1_data.eda import read_rows
from tv1_data.generate import digest, save_json


HOLDOUTS = ('test_time', 'test_area')


def checked_file(root, relative, expected):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f'Invalid artifact path: {relative}')
    if digest(path) != expected:
        raise ValueError(f'Hash mismatch: {relative}')
    return path


def validate_lock(folder, lock_path):
    """Validate provenance before reading any holdout CSV or loading AI code."""
    lock_path = Path(lock_path).resolve()
    lock = json.loads(lock_path.read_text(encoding='utf-8'))
    if lock.get('schema') != VERSION or lock.get('feature_profile') != 'geometry_core':
        raise ValueError('Lock requires DK7.2 / geometry_core')
    if lock.get('feature_order') != list(feature_keys()):
        raise ValueError('Wrong feature order')
    if not lock.get('approved_by') or lock.get('holdouts_used_for_selection') is not False:
        raise ValueError('AI owner must attest that holdouts were not used for selection')
    stamp = datetime.fromisoformat(lock['locked_at'])
    if stamp.utcoffset() is None or stamp > datetime.now(timezone.utc):
        raise ValueError('locked_at must be a timezone-aware past timestamp')
    if digest(folder / 'manifest.json') != lock.get('dataset_manifest_sha256'):
        raise ValueError('Dataset does not match model lock')
    files = lock.get('files', {})
    if not files or lock.get('adapter') not in files:
        raise ValueError('Lock must hash adapter and all model/baseline artifacts')
    for name, sha in files.items():
        checked_file(lock_path.parent, name, sha)
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('fixture') is not False or manifest.get('source') != 'synthetic':
        raise ValueError('Expected non-fixture synthetic dataset')
    if manifest.get('feature_order') != list(feature_keys()):
        raise ValueError('Dataset feature order mismatch')
    return lock, manifest


def metrics(records, backend, target):
    errors = [r[backend][target] - r['observed'][target] for r in records]
    return {'n_routes': len(errors),
            'mae_s': sum(abs(x) for x in errors) / len(errors),
            'rmse_s': math.sqrt(sum(x*x for x in errors) / len(errors)),
            'bias_s': sum(errors) / len(errors)}


def evaluate(folder, lock_path, out):
    folder, lock_path, out = Path(folder), Path(lock_path), Path(out)
    lock, manifest = validate_lock(folder, lock_path)
    lock_sha = digest(lock_path)
    source_root = Path(__file__).resolve().parents[1]
    source_hashes = {name: digest(source_root / name) for name in
                     ('tv1_data/phase3.py', 'shared/contract.py')}
    # Refuse to replace evidence from a previous evaluation.
    if out.exists():
        raise ValueError('Output already exists; use a new evaluation directory')
    for name in ('edges.csv', 'traversals.csv'):
        checked_file(folder, name, manifest['sha256'][name])
    spec = importlib.util.spec_from_file_location('phase3_frozen_adapter', lock_path.parent / lock['adapter'])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    estimators = module.load_estimators(lock_path.parent)
    if set(estimators) != {'model', 'baseline'} or not all(callable(v) for v in estimators.values()):
        raise ValueError('Adapter must supply model and baseline callables')
    edges = {r['edge_id']: r for r in read_rows(folder / 'edges.csv')}
    rows = [r for r in read_rows(folder / 'traversals.csv') if r['split'] in HOLDOUTS]
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in ('split', 'run_id', 'pair_id', 'mode', 'route_id', 'depart_at'))].append(r)
    records, traces = [], {}
    for key, route_rows in sorted(groups.items()):
        split, run, pair, mode, route_id, depart = key
        route_rows.sort(key=lambda r: int(r['seq']))
        if [int(r['seq']) for r in route_rows] != list(range(len(route_rows))):
            raise ValueError('Duplicate or missing route sequence')
        request = {'schema': VERSION, 'feature_profile': 'geometry_core', 'mode': mode,
                   'as_of': depart, 'reference': route_id, 'edges': edges,
                   'routes': [{'route_id': route_id, 'edge_ids': [r['edge_id'] for r in route_rows]}]}
        record = dict(split=split, run_id=run, pair_id=pair, mode=mode, route_id=route_id,
                      depart_at=depart, area=edges[route_rows[0]['edge_id']]['area'],
                      observed={k: sum(float(r[k]) for r in route_rows) for k in ('travel_s', 'heavy_s')})
        calls = []
        def traced(f):
            prediction = tuple(map(float, estimators['model'](f)))
            calls.append({'features': dict(f), 'feature_values': [f[k] for k in feature_keys()],
                          'prediction_s': list(prediction)})
            return prediction
        for name in ('model', 'baseline'):
            result = rollout(request, traced if name == 'model' else estimators[name])
            record[name] = {k: result['results'][0][k] for k in ('travel_s', 'heavy_s')}
        if split not in traces:
            traces[split] = {'row': route_rows[0], 'edge': edges[route_rows[0]['edge_id']],
                             'first_edge_inference': calls[0], 'route_result': record,
                             'note': 'Lead 0 only; subsequent edge times use predictions, never entered_at labels.'}
        records.append(record)
    summary = {}
    for split in HOLDOUTS:
        subset = [r for r in records if r['split'] == split]
        if not subset:
            raise ValueError(f'Empty holdout: {split}')
        split_rows = [r for r in rows if r['split'] == split]
        summary[split] = {'rows': len(split_rows), 'days': len({r['depart_at'][:10] for r in subset}),
                          'routes': len(subset), 'pairs': len({(r['run_id'], r['pair_id']) for r in subset})}
        grouped = {'all': subset}
        for r in subset:
            for label in ('mode=' + r['mode'], 'area=' + r['area'], 'hour=' + r['depart_at'][11:13]):
                grouped.setdefault(label, []).append(r)
        summary[split]['metrics'] = {g: {b: {t: metrics(rs, b, t) for t in ('travel_s', 'heavy_s')}
                                             for b in ('model', 'baseline')} for g, rs in grouped.items()}
    # Detect artifact changes during evaluation before writing successful evidence.
    validate_lock(folder, lock_path)
    if digest(lock_path) != lock_sha:
        raise ValueError('Lock changed during evaluation')
    for name in ('edges.csv', 'traversals.csv'):
        checked_file(folder, name, manifest['sha256'][name])
    out.mkdir(parents=True)
    report = {'status': 'PASS_SYNTHETIC_EVALUATION', 'schema': VERSION, 'source': 'synthetic',
              'feature_profile': 'geometry_core', 'evaluated_at': datetime.now(timezone.utc).isoformat(),
              'lock_sha256': lock_sha, 'lock': lock, 'splits': summary,
              'python_version': platform.python_version(), 'source_sha256': source_hashes,
              'limitations': ['Simulation performance only; no observed HCMC traffic.',
                              'Lead 0 route evaluation only; +15/+30 require separate labels.',
                              'No real trips collected; user benefit not validated.',
                              'heavy_s is simulated seconds, not minutes; no live traffic inputs.',
                              'No prediction intervals assessed. Lock is owner attestation, not proof of non-use.']}
    save_json(out / 'metrics.json', report)
    save_json(out / 'predictions.json', records)
    save_json(out / 'row_to_prediction.json', traces)
    save_json(out / 'worst_cases.json', {s: sorted([r for r in records if r['split'] == s],
              key=lambda r: abs(r['model']['travel_s'] - r['observed']['travel_s']), reverse=True)[:10] for s in HOLDOUTS})
    save_json(out / 'evidence_hashes.json', {p.name: digest(p) for p in sorted(out.glob('*.json'))})
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, default=Path('tv1_data/release'))
    parser.add_argument('--lock', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=Path('tv1_data/private_phase3/evaluation'))
    args = parser.parse_args()
    try:
        report = evaluate(args.dataset, args.lock, args.out)
    except (ValueError, KeyError, OSError) as exc:
        parser.exit(2, f'BLOCKED: {exc}\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
