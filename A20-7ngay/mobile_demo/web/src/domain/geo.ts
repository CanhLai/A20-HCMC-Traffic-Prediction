import type { LatLon } from './types';

const EARTH_RADIUS_M = 6_371_000;
export const MIN_POINT_SEPARATION_M = 30;

/**
 * Convert GeoJSON LineString coordinates ([lon, lat]) to Leaflet ([lat, lon]) ONCE.
 * Rejects swapped coordinates (e.g. [10.8, 106.7]) or non-finite values.
 */
export function geoJsonLineToLatLngs(coords: unknown): [number, number][] {
  if (!Array.isArray(coords) || coords.length < 2) {
    throw new Error('Hình học tuyến phải có ít nhất 2 điểm tọa độ.');
  }
  return coords.map((pair) => {
    if (!Array.isArray(pair) || pair.length !== 2) {
      throw new Error('Mỗi điểm GeoJSON phải có đúng 2 giá trị [lon, lat].');
    }
    const lon = Number(pair[0]);
    const lat = Number(pair[1]);
    if (!Number.isFinite(lon) || !Number.isFinite(lat)) {
      throw new Error('Tọa độ tuyến chứa giá trị không hợp lệ.');
    }
    if (lat < -90 || lat > 90 || lon < -180 || lon > 180) {
      throw new Error('Tọa độ ngoài phạm vi hợp lệ (kiểm tra thứ tự [lon, lat]).');
    }
    return [lat, lon] as [number, number];
  });
}

export function haversineMeters(a: LatLon, b: LatLon): number {
  const toRad = (deg: number) => (deg * Math.PI) / 180;
  const p1 = toRad(a.lat);
  const p2 = toRad(b.lat);
  const dp = toRad(b.lat - a.lat);
  const dl = toRad(b.lon - a.lon);
  const h =
    Math.sin(dp / 2) * Math.sin(dp / 2) +
    Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) * Math.sin(dl / 2);
  return 2 * EARTH_RADIUS_M * Math.asin(Math.min(1, Math.sqrt(Math.max(0, h))));
}

export function arePointsTooClose(
  a: LatLon,
  b: LatLon,
  thresholdM: number = MIN_POINT_SEPARATION_M,
): boolean {
  return haversineMeters(a, b) < thresholdM;
}
