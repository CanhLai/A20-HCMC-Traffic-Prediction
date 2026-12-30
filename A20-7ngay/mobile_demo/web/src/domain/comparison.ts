import { dayDeltaBetweenIsoDates, parseIsoInHcmc } from './hcmcTime';
import { geoJsonLineToLatLngs } from './geo';
import type {
  AnalyzedRow,
  DK72Response,
  DK72ResultRow,
  DisplayRoute,
  MetricBadge,
  MetricKey,
  RouteComparisonAnalysis,
  VehicleMode,
} from './types';

const REQUIRED_LEADS = [0, 15, 30] as const;
const VALID_MODES = new Set<string>(['motorcycle', 'passenger']);
const VALID_SOURCES = new Set<string>(['mock', 'fixture_model', 'synthetic']);
const STRICT_HCMC_ISO_RE =
  /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?\+07:00$/;
const EPS_S = 1e-3;

export interface ValidatedCompareData {
  routes: DisplayRoute[];
  byRouteLead: Map<string, Map<0 | 15 | 30, DK72ResultRow>>;
  dk72: DK72Response;
}

/**
 * Validates DK7.2 response strictly and indexes results by (route_id, lead_min)
 * WITHOUT relying on array ordering. Rejects malformed payloads cleanly.
 */
export function validateDk72Response(
  dk72: unknown,
  displayRoutes: unknown,
  expectedMode?: VehicleMode,
  expectedAsOfIso?: string,
): ValidatedCompareData {
  if (!dk72 || typeof dk72 !== 'object') {
    throw new Error('Phản hồi DK7.2 trống hoặc sai định dạng.');
  }
  const resp = dk72 as DK72Response;
  if (resp.schema !== 'DK7.2') {
    throw new Error('Phiên bản schema không khớp DK7.2.');
  }
  if (resp.feature_profile !== 'geometry_core') {
    throw new Error('feature_profile không khớp geometry_core.');
  }
  if (typeof resp.source !== 'string' || !VALID_SOURCES.has(resp.source)) {
    throw new Error(`Nguồn dự báo không hợp lệ: ${String(resp.source)}`);
  }
  if (!Array.isArray(displayRoutes) || displayRoutes.length === 0 || displayRoutes.length > 3) {
    throw new Error('Cần từ 1 đến 3 tuyến đường hợp lệ.');
  }
  const routes = displayRoutes as DisplayRoute[];
  const routeIds = new Set<string>();
  for (const r of routes) {
    if (!r || typeof r.route_id !== 'string' || !r.route_id || routeIds.has(r.route_id)) {
      throw new Error('route_id thiếu hoặc trùng lặp.');
    }
    if (!Array.isArray(r.allowed_modes) || r.allowed_modes.length === 0) {
      throw new Error(`Tuyến ${r.route_id} thiếu danh sách phương tiện hợp lệ.`);
    }
    for (const m of r.allowed_modes) {
      if (typeof m !== 'string' || !VALID_MODES.has(m)) {
        throw new Error(`Tuyến ${r.route_id} chứa mã phương tiện không hợp lệ.`);
      }
    }
    if (expectedMode && !r.allowed_modes.includes(expectedMode)) {
      throw new Error(`Tuyến ${r.route_id} không hỗ trợ phương tiện đã chọn.`);
    }
    const line = geoJsonLineToLatLngs(r.coordinates);
    // Leaflet renders pins separately. Reject a mixed or incomplete snapshot.
    const [startLat, startLon] = line[0];
    const [endLat, endLon] = line[line.length - 1];
    if (r.origin?.lat !== startLat || r.origin?.lon !== startLon ||
        r.destination?.lat !== endLat || r.destination?.lon !== endLon) {
      throw new Error('Ghim đầu hoặc cuối không khớp với hình học tuyến.');
    }
    routeIds.add(r.route_id);
  }

  if (resp.status === 'unsupported' || !Array.isArray(resp.results) || resp.results.length === 0) {
    throw new Error('Không có kết quả dự báo hợp lệ cho hành trình này.');
  }
  if (resp.results.length !== routes.length * REQUIRED_LEADS.length) {
    throw new Error('Số lượng hàng kết quả không khớp số tuyến × 3 mốc giờ.');
  }

  let expectedAsOfEpoch: number | null = null;
  if (expectedAsOfIso) {
    if (!STRICT_HCMC_ISO_RE.test(expectedAsOfIso)) {
      throw new Error('Mốc giờ gốc đối chiếu không hợp lệ (+07:00).');
    }
    expectedAsOfEpoch = Date.parse(expectedAsOfIso);
    if (!Number.isFinite(expectedAsOfEpoch)) {
      throw new Error('Mốc giờ gốc đối chiếu không hợp lệ.');
    }
  }

  const byRouteLead = new Map<string, Map<0 | 15 | 30, DK72ResultRow>>();
  for (const rawRow of resp.results) {
    if (!rawRow || typeof rawRow !== 'object') {
      throw new Error('Có hàng kết quả không hợp lệ.');
    }
    const {
      route_id: rid,
      lead_min: lead,
      depart_at: dep,
      arrive_at: arr,
      length_m: lenM,
      travel_s: travelS,
      heavy_s: heavyS,
      eta_low_s: etaLow,
      eta_high_s: etaHigh,
    } = rawRow;

    if (!routeIds.has(rid)) {
      throw new Error(`Kết quả chứa route_id không khớp: ${String(rid)}`);
    }
    if (lead !== 0 && lead !== 15 && lead !== 30) {
      throw new Error('Mốc lead_min phải thuộc 0, 15 hoặc 30 phút.');
    }
    if (
      typeof dep !== 'string' ||
      !STRICT_HCMC_ISO_RE.test(dep) ||
      typeof arr !== 'string' ||
      !STRICT_HCMC_ISO_RE.test(arr)
    ) {
      throw new Error('Giờ đi hoặc giờ đến thiếu múi giờ +07:00 hợp lệ.');
    }
    const depEpoch = Date.parse(dep);
    const arrEpoch = Date.parse(arr);
    if (!Number.isFinite(depEpoch) || !Number.isFinite(arrEpoch)) {
      throw new Error('Giờ đi hoặc giờ đến không hợp lệ.');
    }
    if (typeof lenM !== 'number' || !Number.isFinite(lenM) || lenM <= 0) {
      throw new Error('Chiều dài tuyến không hợp lệ.');
    }
    if (typeof travelS !== 'number' || !Number.isFinite(travelS) || travelS <= 0) {
      throw new Error('Thời gian di chuyển phải lớn hơn 0.');
    }
    if (typeof heavyS !== 'number' || !Number.isFinite(heavyS) || heavyS < 0 || heavyS > travelS + EPS_S) {
      throw new Error('Thời gian ùn nặng không hợp lệ.');
    }
    if (arrEpoch <= depEpoch) {
      throw new Error('Giờ đến phải sau giờ xuất phát.');
    }
    const elapsedS = (arrEpoch - depEpoch) / 1000;
    if (Math.abs(elapsedS - travelS) > 1.5) {
      throw new Error('Giờ đến không khớp với giờ đi cộng thời gian di chuyển.');
    }
    if (expectedAsOfEpoch !== null) {
      const actualLeadS = (depEpoch - expectedAsOfEpoch) / 1000;
      if (Math.abs(actualLeadS - lead * 60) > 1.0) {
        throw new Error(`Giờ xuất phát mốc +${lead} không khớp với mốc gốc.`);
      }
    }

    const hasLow = etaLow !== null && etaLow !== undefined;
    const hasHigh = etaHigh !== null && etaHigh !== undefined;
    if (hasLow !== hasHigh) {
      throw new Error('Khoảng dự báo ETA bị thiếu một đầu.');
    }
    if (hasLow && hasHigh) {
      if (
        typeof etaLow !== 'number' ||
        typeof etaHigh !== 'number' ||
        !Number.isFinite(etaLow) ||
        !Number.isFinite(etaHigh) ||
        etaLow < 0 ||
        etaLow > travelS + EPS_S ||
        etaHigh < travelS - EPS_S
      ) {
        throw new Error('Khoảng dự báo ETA nằm ngoài miền hợp lệ.');
      }
    }

    let inner = byRouteLead.get(rid);
    if (!inner) {
      inner = new Map<0 | 15 | 30, DK72ResultRow>();
      byRouteLead.set(rid, inner);
    }
    if (inner.has(lead)) {
      throw new Error(`Trùng kết quả cho cặp (${rid}, +${lead}).`);
    }
    inner.set(lead, rawRow);
  }

  for (const rid of routeIds) {
    const inner = byRouteLead.get(rid);
    if (!inner) {
      throw new Error(`Thiếu kết quả cho tuyến ${rid}.`);
    }
    for (const lead of REQUIRED_LEADS) {
      if (!inner.has(lead)) {
        throw new Error(`Tuyến ${rid} thiếu mốc xuất phát +${lead} phút.`);
      }
    }
  }

  return { routes, byRouteLead, dk72: resp };
}

/**
 * Formats duration in Vietnamese:
 * - 0 -> "0 phút"
 * - 0 < s < 60 -> "<1 phút"
 * - >= 60 -> rounded minute (or giờ + phút when >= 60 min)
 */
export function formatDurationVi(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds <= 0) {
    return '0 phút';
  }
  if (seconds < 60) {
    return '<1 phút';
  }
  const totalMin = Math.round(seconds / 60);
  if (totalMin < 60) {
    return `${totalMin} phút`;
  }
  const hours = Math.floor(totalMin / 60);
  const mins = totalMin % 60;
  return mins === 0 ? `${hours} giờ` : `${hours} giờ ${mins} phút`;
}

export function formatDistanceKmVi(lengthM: number): string {
  if (!Number.isFinite(lengthM) || lengthM <= 0) return '0 m';
  if (lengthM < 1000) {
    return `${Math.round(lengthM)} m`;
  }
  const km = (lengthM / 1000).toFixed(2).replace('.', ',');
  return `${km} km`;
}

export function formatSignedSecondsVi(deltaS: number): string {
  if (Math.abs(deltaS) < EPS_S) return '0 giây';
  const sign = deltaS > 0 ? '+' : '-';
  return `${sign}${Math.abs(deltaS).toFixed(1).replace('.', ',')} giây`;
}

/**
 * Arrival-first delta phrasing for M1.1:
 * - Clearly distinguishes exact equality ("như nhau") vs sub-minute delta ("gần như nhau").
 * - Never rounds minutes before comparing raw seconds.
 */
export function buildDeltaSummary(
  row: DK72ResultRow,
  baseline: DK72ResultRow,
  _isCustomFutureTime: boolean,
): string | null {
  void _isCustomFutureTime;
  if (row.lead_min === 0) return null;
  const travelDeltaS = row.travel_s - baseline.travel_s;
  const arriveDeltaS = (Date.parse(row.arrive_at) - Date.parse(baseline.arrive_at)) / 1000;

  let arrivePhrase: string;
  if (Math.abs(arriveDeltaS) < EPS_S) {
    arrivePhrase = 'Đến cùng lúc.';
  } else if (arriveDeltaS > 0 && arriveDeltaS < 60) {
    arrivePhrase = 'Muộn hơn dưới 1 phút.';
  } else if (arriveDeltaS < 0 && arriveDeltaS > -60) {
    arrivePhrase = 'Sớm hơn dưới 1 phút.';
  } else if (arriveDeltaS >= 60) {
    arrivePhrase = `Muộn hơn khoảng ${Math.round(arriveDeltaS / 60)} phút.`;
  } else {
    arrivePhrase = `Sớm hơn khoảng ${Math.round(Math.abs(arriveDeltaS) / 60)} phút.`;
  }

  let travelPhrase: string;
  if (Math.abs(travelDeltaS) < EPS_S) {
    travelPhrase = 'Thời gian chạy như nhau.';
  } else if (Math.abs(travelDeltaS) < 60) {
    travelPhrase = 'Thời gian chạy gần như nhau.';
  } else if (travelDeltaS <= -60) {
    travelPhrase = `Chạy ít hơn ${Math.round(Math.abs(travelDeltaS) / 60)} phút.`;
  } else {
    travelPhrase = `Chạy lâu hơn ${Math.round(travelDeltaS / 60)} phút.`;
  }

  return `${arrivePhrase} ${travelPhrase}`;
}

function computeWinners(
  rows: DK72ResultRow[],
  getter: (r: DK72ResultRow) => number,
): Set<0 | 15 | 30> {
  let minVal = Infinity;
  for (const r of rows) {
    const v = getter(r);
    if (v < minVal) minVal = v;
  }
  const winners = new Set<0 | 15 | 30>();
  for (const r of rows) {
    if (getter(r) <= minVal + EPS_S) {
      winners.add(r.lead_min);
    }
  }
  return winners;
}

const METRIC_LABELS: Record<MetricKey, { single: string; tie: string }> = {
  earliestArrival: { single: 'Đến sớm nhất', tie: 'Đồng hạng đến sớm nhất' },
  shortestTravel: {
    single: 'Thời gian chạy ngắn nhất',
    tie: 'Đồng hạng thời gian chạy ngắn nhất',
  },
  leastHeavy: { single: 'Ít ùn nặng nhất', tie: 'Đồng hạng ít ùn nặng nhất' },
};

/**
 * Compares the 3 departure times (0 / +15 / +30) for ONE route and ONE vehicle
 * using raw unrounded seconds and arrival epoch ms.
 */
export function analyzeRouteComparison(
  routeId: string,
  rowsByLead: Map<0 | 15 | 30, DK72ResultRow>,
  baseAsOfIso: string,
  isCustomFutureTime: boolean,
  advice: string | null = null,
): RouteComparisonAnalysis {
  const orderedRows = REQUIRED_LEADS.map((lead) => {
    const row = rowsByLead.get(lead);
    if (!row) {
      throw new Error(`Thiếu mốc +${lead} phút cho tuyến ${routeId}`);
    }
    return row;
  });

  const baseline = orderedRows[0];
  const baseDate = parseIsoInHcmc(baseAsOfIso).isoDate;

  const arrivalWinners = computeWinners(orderedRows, (r) => Date.parse(r.arrive_at) / 1000);
  const travelWinners = computeWinners(orderedRows, (r) => r.travel_s);
  const heavyWinners = computeWinners(orderedRows, (r) => r.heavy_s);

  const allTiedLabels: string[] = [];
  if (arrivalWinners.size === 3) allTiedLabels.push('giờ đến');
  if (travelWinners.size === 3) allTiedLabels.push('thời gian chạy');
  if (heavyWinners.size === 3) allTiedLabels.push('thời gian ùn nặng');

  const winnerMaps: { key: MetricKey; set: Set<0 | 15 | 30> }[] = [
    { key: 'earliestArrival', set: arrivalWinners },
    { key: 'shortestTravel', set: travelWinners },
    { key: 'leastHeavy', set: heavyWinners },
  ];

  const analyzedRows: AnalyzedRow[] = orderedRows.map((row) => {
    const dep = parseIsoInHcmc(row.depart_at);
    const arr = parseIsoInHcmc(row.arrive_at);
    const badges: MetricBadge[] = [];

    for (const { key, set } of winnerMaps) {
      // Omit badge when all 3 options tie equally
      if (set.size === 3) continue;
      if (set.has(row.lead_min)) {
        const isTie = set.size === 2;
        badges.push({
          metric: key,
          label: isTie ? METRIC_LABELS[key].tie : METRIC_LABELS[key].single,
          isTie,
        });
      }
    }

    const etaRangeText =
      row.eta_low_s !== null && row.eta_high_s !== null
        ? `${formatDurationVi(row.eta_low_s)} - ${formatDurationVi(row.eta_high_s)}`
        : null;

    return {
      leadMin: row.lead_min,
      row,
      departClock: dep.hhmm,
      departDayDelta: dayDeltaBetweenIsoDates(baseDate, dep.isoDate),
      arriveClock: arr.hhmm,
      arriveDayDelta: dayDeltaBetweenIsoDates(baseDate, arr.isoDate),
      travelText: formatDurationVi(row.travel_s),
      heavyText: formatDurationVi(row.heavy_s),
      etaRangeText,
      badges,
      deltaSummary: buildDeltaSummary(row, baseline, isCustomFutureTime),
    };
  });

  const allEqualNote =
    allTiedLabels.length === 3
      ? 'Ba mốc xuất phát có kết quả tương đương nhau.'
      : allTiedLabels.length > 0
        ? `Ba mốc có ${allTiedLabels.join(', ')} như nhau.`
        : null;

  const adviceNote =
    advice === null
      ? 'Tự so sánh theo nhu cầu. Ứng dụng chưa tự động khuyến nghị chọn giờ.'
      : advice;

  return {
    routeId,
    lengthM: baseline.length_m,
    lengthText: formatDistanceKmVi(baseline.length_m),
    rows: analyzedRows,
    allEqualNote,
    adviceNote,
  };
}

/** Human-friendly display name for routes (keeps R0/R1 ID in data & details). */
export function getRouteDisplayName(routeId: string, index: number): string {
  if (routeId === 'R0') return 'Tuyến 1';
  if (routeId === 'R1') return 'Tuyến 2';
  if (routeId === 'R2') return 'Tuyến 3';
  return `Tuyến ${index + 1}`;
}
