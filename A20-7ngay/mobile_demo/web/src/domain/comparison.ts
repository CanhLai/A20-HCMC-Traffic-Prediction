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
const EPS_S = 1e-3;
const SUB_MINUTE_EPS_S = 0.5;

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
): ValidatedCompareData {
  void expectedMode;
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
  if (!Array.isArray(displayRoutes) || displayRoutes.length === 0 || displayRoutes.length > 3) {
    throw new Error('Cần từ 1 đến 3 tuyến đường hợp lệ.');
  }
  const routes = displayRoutes as DisplayRoute[];
  const routeIds = new Set<string>();
  for (const r of routes) {
    if (!r || typeof r.route_id !== 'string' || !r.route_id || routeIds.has(r.route_id)) {
      throw new Error('route_id thiếu hoặc trùng lặp.');
    }
    if (expectedMode && Array.isArray(r.allowed_modes) && !r.allowed_modes.includes(expectedMode)) {
      throw new Error(`Tuyến ${r.route_id} không hỗ trợ phương tiện đã chọn.`);
    }
    geoJsonLineToLatLngs(r.coordinates);
    routeIds.add(r.route_id);
  }

  if (resp.status === 'unsupported' || !Array.isArray(resp.results) || resp.results.length === 0) {
    throw new Error('Không có kết quả dự báo hợp lệ cho hành trình này.');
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
    const depEpoch = Date.parse(dep);
    const arrEpoch = Date.parse(arr);
    if (!Number.isFinite(depEpoch) || !Number.isFinite(arrEpoch)) {
      throw new Error('Giờ đi hoặc giờ đến không hợp lệ.');
    }
    if (!Number.isFinite(lenM) || lenM <= 0) {
      throw new Error('Chiều dài tuyến không hợp lệ.');
    }
    if (!Number.isFinite(travelS) || travelS <= 0) {
      throw new Error('Thời gian di chuyển phải lớn hơn 0.');
    }
    if (!Number.isFinite(heavyS) || heavyS < 0 || heavyS > travelS + EPS_S) {
      throw new Error('Thời gian ùn nặng không hợp lệ.');
    }
    const hasLow = etaLow !== null && etaLow !== undefined;
    const hasHigh = etaHigh !== null && etaHigh !== undefined;
    if (hasLow !== hasHigh) {
      throw new Error('Khoảng dự báo ETA bị thiếu một đầu.');
    }
    if (hasLow && hasHigh) {
      if (
        !Number.isFinite(etaLow) ||
        !Number.isFinite(etaHigh) ||
        (etaLow as number) < 0 ||
        (etaLow as number) > travelS + EPS_S ||
        (etaHigh as number) < travelS - EPS_S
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
 * Formats duration in Vietnamese strictly following section 3 rules:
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

function formatDeltaMagnitude(absSeconds: number): string {
  if (absSeconds < 60) {
    return '<1 phút';
  }
  return formatDurationVi(absSeconds);
}

export function buildDeltaSummary(
  row: DK72ResultRow,
  baseline: DK72ResultRow,
  isCustomFutureTime: boolean,
): string | null {
  if (row.lead_min === 0) return null;
  const baselineLabel = isCustomFutureTime ? 'mốc gốc' : 'đi ngay';
  const travelDeltaS = row.travel_s - baseline.travel_s;
  const arriveDeltaS = (Date.parse(row.arrive_at) - Date.parse(baseline.arrive_at)) / 1000;

  let travelPhrase: string;
  if (Math.abs(travelDeltaS) < SUB_MINUTE_EPS_S) {
    travelPhrase = 'Đi tương đương';
  } else if (travelDeltaS < 0) {
    travelPhrase = `Đi ít hơn ${formatDeltaMagnitude(Math.abs(travelDeltaS))}`;
  } else {
    travelPhrase = `Đi lâu hơn ${formatDeltaMagnitude(Math.abs(travelDeltaS))}`;
  }

  let arrivePhrase: string;
  if (Math.abs(arriveDeltaS) < SUB_MINUTE_EPS_S) {
    arrivePhrase = 'đến cùng lúc';
  } else if (arriveDeltaS < 0) {
    arrivePhrase = `đến sớm hơn ${formatDeltaMagnitude(Math.abs(arriveDeltaS))}`;
  } else {
    arrivePhrase = `đến muộn hơn ${formatDeltaMagnitude(Math.abs(arriveDeltaS))}`;
  }

  return `${travelPhrase}, ${arrivePhrase} so với ${baselineLabel}`;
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
  shortestTravel: { single: 'Đi ngắn nhất', tie: 'Đồng hạng đi ngắn nhất' },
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
  if (travelWinners.size === 3) allTiedLabels.push('thời gian đi');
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
