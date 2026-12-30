import { fetchCapabilities, fetchDemoRoutes } from './compareApi';

// Never infer the backend from a failed request. Until both responses are
// checked, the screen must not issue predictions or select a legacy fixture.
export async function loadStartup(signal: AbortSignal) {
  const [caps, catalog] = await Promise.all([fetchCapabilities(signal), fetchDemoRoutes(signal)]);
  if (caps.schema !== 'DK7.2' || caps.feature_profile !== 'geometry_core' ||
      !['mock', 'model'].includes(caps.backend) ||
      (caps.backend === 'model' && caps.live_routing_enabled !== false)) {
    throw new Error('INVALID_CAPABILITIES');
  }
  const scenarios = catalog.scenarios;
  if (catalog.schema !== 'DK7.2' || catalog.route_source_kind !== 'fixture' ||
      catalog.access_verified !== false || catalog.navigation_safe !== false ||
      !Array.isArray(scenarios) || scenarios.length !== 10 ||
      new Set(scenarios.map((s) => s.id)).size !== 10 ||
      scenarios.some((s) => !/^S(0[1-9]|10)$/.test(s.id) || s.not_actual_road !== true ||
        typeof s.label !== 'string' || !s.label.trim())) {
    throw new Error('INVALID_CATALOG');
  }
  return { caps, catalog };
}
