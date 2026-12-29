export type VehicleMode = 'motorcycle' | 'passenger';
export type TimeMode = 'now' | 'custom';
export type SheetSnap = 'collapsed' | 'half' | 'expanded';
export type InputMode = 'idle' | 'sample' | 'custom';
export type PointTarget = 'A' | 'B';

export interface LatLon {
  lat: number;
  lon: number;
}

export interface SelectedPlace {
  id?: string;
  label: string;
  subtitle?: string;
  coords: LatLon;
  kind: 'landmark' | 'pin' | 'sample';
}

export interface HcmcLandmark {
  id: string;
  name: string;
  district: string;
  coords: LatLon;
  aliases: string[];
  source: string;
}

export interface DemoScenarioSummary {
  id: string;
  label: string;
  origin: string;
  destination: string;
  synthetic_polyline_length_m: number;
  not_actual_road: boolean;
}

export interface DemoRoutesResponse {
  catalog_id: string;
  schema: string;
  seed: number | null;
  route_source_kind: 'fixture';
  access_verified: boolean;
  navigation_safe: boolean;
  warning: string;
  scenarios: DemoScenarioSummary[];
}

export interface CapabilitiesResponse {
  stage: string;
  mode_availability?: {
    sample: boolean;
    live_route_probe: boolean;
  };
  sample_available: boolean;
  demo_routes_count?: number;
  live_routing_enabled: boolean;
  routing_configured: boolean;
  route_provider?: string | null;
  backend: string;
  schema: string;
  feature_profile: string;
  timezone: string;
}

export interface UiSourceInfo {
  app_mode?: 'SAMPLE' | 'LIVE_ROUTE_PROBE';
  route_source_kind: 'fixture' | 'probe' | 'verified';
  route_source_label: string;
  prediction_source_label: string;
  badge_text: string;
  disclaimer_text?: string;
  is_verified_routing: boolean;
  is_real_traffic: boolean;
}

export interface DisplayRoute {
  route_id: string;
  allowed_modes: string[];
  access_verified: boolean;
  /** GeoJSON [lon, lat] pairs preserved as sent by Python API */
  coordinates: [number, number][];
  origin: LatLon;
  destination: LatLon;
}

export interface DK72ResultRow {
  route_id: string;
  lead_min: 0 | 15 | 30;
  depart_at: string;
  arrive_at: string;
  length_m: number;
  travel_s: number;
  heavy_s: number;
  eta_low_s: number | null;
  eta_high_s: number | null;
}

export interface DK72Response {
  schema: string;
  source: string;
  feature_profile: string;
  status: string;
  advice: string | null;
  results: DK72ResultRow[];
}

export interface CompareApiResponse {
  mode?: VehicleMode;
  request_id: string;
  input_type: 'sample' | 'custom';
  scenario_id?: string | null;
  scenario_meta?: DemoScenarioSummary | null;
  ui_source: UiSourceInfo;
  display_routes: DisplayRoute[];
  dk72_response: DK72Response;
}

export interface ApiErrorPayload {
  code?: string;
  message?: string;
  detail?: string;
  can_use_sample?: boolean;
}

export type UiErrorCode =
  | 'ROUTING_NOT_CONFIGURED'
  | 'AUTH_ERROR'
  | 'NO_ROUTE_FOR_MODE'
  | 'RATE_LIMITED'
  | 'TIMEOUT'
  | 'NETWORK_ERROR'
  | 'DK72_INVALID_RESULT'
  | 'INVALID_REQUEST'
  | 'UPSTREAM_ERROR'
  | 'BACKEND_UNAVAILABLE'
  | 'SERVER_ERROR';

export interface UiErrorState {
  code: UiErrorCode;
  title: string;
  detail: string;
  canUseSample: boolean;
  canRetry: boolean;
  canEditPoints: boolean;
}

export type MetricKey = 'earliestArrival' | 'shortestTravel' | 'leastHeavy';

export interface MetricBadge {
  metric: MetricKey;
  label: string;
  isTie: boolean;
}

export interface AnalyzedRow {
  leadMin: 0 | 15 | 30;
  row: DK72ResultRow;
  departClock: string;
  departDayDelta: number;
  arriveClock: string;
  arriveDayDelta: number;
  travelText: string;
  heavyText: string;
  etaRangeText: string | null;
  badges: MetricBadge[];
  deltaSummary: string | null;
}

export interface RouteComparisonAnalysis {
  routeId: string;
  lengthM: number;
  lengthText: string;
  rows: AnalyzedRow[];
  allEqualNote: string | null;
  adviceNote: string;
}
