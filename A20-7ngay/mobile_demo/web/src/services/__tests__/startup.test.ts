import { afterEach, describe, expect, it, vi } from 'vitest';
import { loadStartup } from '../startup';
import { mapScenarioError } from '../compareApi';

const caps = {
  backend: 'model', schema: 'DK7.2', feature_profile: 'geometry_core', live_routing_enabled: false,
};
const catalog = {
  schema: 'DK7.2', route_source_kind: 'fixture', access_verified: false, navigation_safe: false,
  scenarios: Array.from({ length: 10 }, (_, i) => ({
    id: `S${String(i + 1).padStart(2, '0')}`, label: 'A → B', not_actual_road: true,
  })),
};

afterEach(() => { vi.unstubAllGlobals(); });

function boot(server: object, routes: object) {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => ({
    ok: true, json: async () => url === '/api/capabilities' ? server : routes,
  })));
  return loadStartup(new AbortController().signal);
}

describe('Scenario startup', () => {
  it('requires both validated responses', async () => {
    await expect(boot(caps, catalog)).resolves.toEqual({ caps, catalog });
  });
  it.each([{ backend: '' }, { schema: 'DK7.1' }, { live_routing_enabled: true }])(
    'rejects inconsistent capabilities %j', async (change) => {
      await expect(boot({ ...caps, ...change }, catalog)).rejects.toThrow('INVALID_CAPABILITIES');
    },
  );
  it.each([
    { scenarios: catalog.scenarios.slice(1) },
    { scenarios: [...catalog.scenarios.slice(1), catalog.scenarios[1]] },
    { navigation_safe: true },
    { access_verified: true },
  ])('rejects incomplete or misleading catalogs %#', async (change) => {
    await expect(boot(caps, { ...catalog, ...change })).rejects.toThrow('INVALID_CATALOG');
  });
  it.each([401, 403, 500, 503])('offers retry without routing or fallback for HTTP %i', (status) => {
    const error = mapScenarioError(status);
    expect(error).toMatchObject({ canUseSample: false, canRetry: true, canEditPoints: false });
    expect(error.title + error.detail).not.toMatch(/tìm đường|định tuyến|tuyến mẫu/);
  });
});
