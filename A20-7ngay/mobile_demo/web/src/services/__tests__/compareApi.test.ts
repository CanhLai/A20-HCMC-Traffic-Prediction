import { afterEach, describe, expect, it, vi } from 'vitest';
import { fetchDemoRoutes, mapHttpErrorToUiError, requestCompare } from '../compareApi';

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('mapHttpErrorToUiError', () => {
  it('maps BACKEND_UNAVAILABLE without offering sample fallback', () => {
    const err = mapHttpErrorToUiError(503, 'BACKEND_UNAVAILABLE');
    expect(err.code).toBe('BACKEND_UNAVAILABLE');
    expect(err.canUseSample).toBe(false);
    expect(err.canRetry).toBe(true);
  });

  it('maps ROUTING_NOT_CONFIGURED, AUTH_ERROR, RATE_LIMITED, TIMEOUT', () => {
    expect(mapHttpErrorToUiError(503, 'ROUTING_NOT_CONFIGURED').code).toBe('ROUTING_NOT_CONFIGURED');
    expect(mapHttpErrorToUiError(502, 'AUTH_ERROR').code).toBe('AUTH_ERROR');
    expect(mapHttpErrorToUiError(401).code).toBe('AUTH_ERROR');
    expect(mapHttpErrorToUiError(403).code).toBe('AUTH_ERROR');
    expect(mapHttpErrorToUiError(429, 'RATE_LIMITED').code).toBe('RATE_LIMITED');
    expect(mapHttpErrorToUiError(504, 'TIMEOUT').code).toBe('TIMEOUT');
  });

  it('maps NO_ROUTE_FOR_MODE, INVALID_ROUTE_GEOMETRY, INVALID_REQUEST, UPSTREAM_ERROR', () => {
    expect(mapHttpErrorToUiError(422, 'NO_ROUTE_FOR_MODE').code).toBe('NO_ROUTE_FOR_MODE');
    expect(mapHttpErrorToUiError(502, 'INVALID_ROUTE_GEOMETRY').code).toBe('DK72_INVALID_RESULT');
    expect(mapHttpErrorToUiError(400, 'INVALID_REQUEST').code).toBe('INVALID_REQUEST');
    expect(mapHttpErrorToUiError(502, 'UPSTREAM_ERROR').code).toBe('UPSTREAM_ERROR');
    expect(mapHttpErrorToUiError(500).code).toBe('UPSTREAM_ERROR');
  });
});

describe('demo routes API client', () => {
  it.each([401, 403, 500])('keeps upstream error text out of the UI (%i)', async (status) => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: false, status,
      json: async () => ({ message: 'private-title', detail: 'private-detail' }),
    }));
    const error = await requestCompare({
      input_type: 'sample', scenario_id: 'S01', mode: 'motorcycle', as_of: '2026-12-28T17:00:00+07:00',
    }).catch((err) => err);
    expect(error.uiError.code).toBe(status === 500 ? 'UPSTREAM_ERROR' : 'AUTH_ERROR');
    expect(JSON.stringify(error.uiError)).not.toContain('private-');
  });

  it('fetches read-only /api/demo-routes catalog', async () => {
    const mockCatalog = {
      catalog_id: 'A20-SYNTHETIC-10-v1',
      schema: 'DK7.2',
      seed: 120,
      route_source_kind: 'fixture',
      access_verified: false,
      navigation_safe: false,
      warning: 'Đây là tuyến hình học giả định, không phải đường thật. ETA/ùn tắc chỉ minh họa, không dùng dẫn đường.',
      scenarios: [{ id: 'S01', label: 'A → B', origin: 'A', destination: 'B', synthetic_polyline_length_m: 600.6, not_actual_road: true }],
    };
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockCatalog,
    });
    vi.stubGlobal('fetch', fetchMock);

    const out = await fetchDemoRoutes();
    expect(fetchMock).toHaveBeenCalledWith('/api/demo-routes', { method: 'GET', signal: undefined });
    expect(out.scenarios[0].id).toBe('S01');
  });

  it('sends only scenario_id (no raw geometry) in sample compare requests', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ request_id: 'r1', input_type: 'sample', scenario_id: 'S05' }),
    });
    vi.stubGlobal('fetch', fetchMock);

    await requestCompare({
      input_type: 'sample',
      scenario_id: 'S05',
      mode: 'motorcycle',
      as_of: '2026-12-28T17:00:00+07:00',
    });

    const [, init] = fetchMock.mock.calls[0];
    const sent = JSON.parse(init.body);
    expect(sent.scenario_id).toBe('S05');
    expect(sent.geometry).toBeUndefined();
    expect(sent.coordinates).toBeUndefined();
  });
});
