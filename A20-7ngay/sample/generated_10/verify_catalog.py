#!/usr/bin/env python3
"""Validate all 10 hypothetical scenarios; check DK7.2 adapter when installed in A20-7ngay.

Usage in the repository root A20-7ngay:
  python sample/generated_10/verify_catalog.py
"""
from __future__ import annotations
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
A20_ROOT = HERE.parents[1]
sys.path.insert(0, str(A20_ROOT))


def check() -> None:
    catalog = json.loads((HERE/'catalog.json').read_text(encoding='utf-8'))
    scenarios = catalog['scenarios']
    assert catalog['schema'] == 'DK7.2' and len(scenarios) == 10
    assert len({s['id'] for s in scenarios}) == 10
    try:
        from shared.route_adapter import build_request
        from shared.contract import mock_predict
    except ImportError:
        build_request = None
        mock_predict = None
        print('DK7.2 modules not mounted: checking fixture structure only.')
    checked = 0
    for scenario in scenarios:
        payload = json.loads((HERE/scenario['file']).read_text(encoding='utf-8'))
        assert payload['schema'] == 'DK7.2'
        assert payload['source_kind'] == 'fixture'
        assert payload['demo_metadata']['not_actual_road'] is True
        assert payload['demo_metadata']['not_real_traffic'] is True
        assert payload['demo_metadata']['scenario_id'] == scenario['id']
        assert payload['routes'][0]['access_verified'] is False
        coords = payload['routes'][0]['geometry']['coordinates']
        assert len(coords) >= 3
        for pt in coords:
            assert len(pt) == 2
            assert math.isfinite(pt[0]) and math.isfinite(pt[1])
            assert 106.6 < pt[0] < 106.8 and 10.7 < pt[1] < 10.9
        assert coords[0] != coords[-1]
        for mode in ['motorcycle', 'passenger']:
            assert mode in payload['routes'][0]['allowed_modes']
            if build_request:
                req = build_request(payload, mode=mode)
                assert req['feature_profile'] == 'geometry_core'
                assert req['route_provenance']['source_kind'] == 'fixture'
                assert all(0 < edge['length_m'] <= 500.001 for edge in req['edges'].values())
                prediction = mock_predict(req)
                assert prediction['schema'] == 'DK7.2'
                assert prediction['source'] == 'mock'
                assert len(prediction['results']) == 3
            checked += 1
    print(f'PASS: {len(scenarios)} invented scenarios × 2 vehicle modes = {checked} fixtures checked.')
    if build_request is None:
        print('NOTE: run inside the A20-7ngay repo to additionally test build_request/mock_predict.')
    print('WARNING: PASS does not establish any real road or legal vehicle access.')


if __name__ == '__main__':
    check()
