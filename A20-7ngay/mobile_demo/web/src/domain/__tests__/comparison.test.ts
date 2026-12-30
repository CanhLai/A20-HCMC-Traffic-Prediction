import { describe, expect, it } from 'vitest';
import {
  analyzeRouteComparison,
  formatDurationVi,
  getRouteDisplayName,
  validateDk72Response,
} from '../comparison';
import snapshots from '../../data/m1PythonSnapshots.json';
import type { DK72ResultRow, DisplayRoute } from '../types';

function makeRow(
  route_id: string,
  lead_min: 0 | 15 | 30,
  depart_at: string,
  arrive_at: string,
  travel_s: number,
  heavy_s: number,
  eta_low_s: number | null = null,
  eta_high_s: number | null = null,
): DK72ResultRow {
  return {
    route_id,
    lead_min,
    depart_at,
    arrive_at,
    length_m: 10000,
    travel_s,
    heavy_s,
    eta_low_s,
    eta_high_s,
  };
}

describe('comparison (M1.1 arrival-first + strict DK7.2 validation)', () => {
  it('uses arrival-first phrasing for Section 3 layout example', () => {
    const map = new Map<0 | 15 | 30, DK72ResultRow>([
      [0, makeRow('R0', 0, '2026-12-21T17:00:00+07:00', '2026-12-21T17:32:00+07:00', 1920, 540)],
      [15, makeRow('R0', 15, '2026-12-21T17:15:00+07:00', '2026-12-21T17:38:00+07:00', 1380, 240)],
      [30, makeRow('R0', 30, '2026-12-21T17:30:00+07:00', '2026-12-21T17:50:00+07:00', 1200, 120)],
    ]);

    const res = analyzeRouteComparison('R0', map, '2026-12-21T17:00:00+07:00', false, null);
    expect(res.rows[0].badges.map((b) => b.label)).toEqual(['Đến sớm nhất']);
    expect(res.rows[1].deltaSummary).toBe('Muộn hơn khoảng 6 phút. Chạy ít hơn 9 phút.');
    expect(res.rows[2].badges.map((b) => b.label)).toEqual([
      'Thời gian chạy ngắn nhất',
      'Ít ùn nặng nhất',
    ]);
    expect(res.adviceNote).toContain('chưa tự động khuyến nghị');
  });

  it('distinguishes sub-minute delta ("gần như nhau") vs exact equality ("như nhau")', () => {
    const snap = snapshots['motorcycle|2026-12-21T17:00:00+07:00'];
    const validated = validateDk72Response(
      snap.dk72_response,
      snap.display_routes as DisplayRoute[],
      'motorcycle',
      '2026-12-21T17:00:00+07:00',
    );
    const res = analyzeRouteComparison(
      'R0',
      validated.byRouteLead.get('R0')!,
      '2026-12-21T17:00:00+07:00',
      true,
      null,
    );
    // 172.256s vs 171.412s (+0.844s) -> MUST say "gần như nhau" (NOT "như nhau")
    expect(res.rows[1].deltaSummary).toBe(
      'Muộn hơn khoảng 15 phút. Thời gian chạy gần như nhau.',
    );
    // And winner math still uses raw unrounded seconds!
    expect(res.rows[0].badges.some((b) => b.metric === 'shortestTravel' && !b.isTie)).toBe(true);
  });

  it('handles exact 3-way tie vs partial 2-way tie', () => {
    const allThreeTie = new Map<0 | 15 | 30, DK72ResultRow>([
      [0, makeRow('R0', 0, '2026-12-21T10:00:00+07:00', '2026-12-21T10:40:00+07:00', 2400, 300)],
      [15, makeRow('R0', 15, '2026-12-21T10:15:00+07:00', '2026-12-21T10:40:00+07:00', 1500, 300)],
      [30, makeRow('R0', 30, '2026-12-21T10:30:00+07:00', '2026-12-21T10:40:00+07:00', 600, 300)],
    ]);
    const res = analyzeRouteComparison('R0', allThreeTie, '2026-12-21T10:00:00+07:00', false, null);
    expect(res.rows[0].badges).toEqual([]);
    expect(res.rows[2].badges.map((b) => b.label)).toEqual(['Thời gian chạy ngắn nhất']);
    expect(res.allEqualNote).toContain('giờ đến, thời gian ùn nặng như nhau');

    const exactEqualTravel = new Map<0 | 15 | 30, DK72ResultRow>([
      [0, makeRow('R0', 0, '2026-12-21T10:00:00+07:00', '2026-12-21T10:10:00+07:00', 600, 120)],
      [15, makeRow('R0', 15, '2026-12-21T10:15:00+07:00', '2026-12-21T10:25:00+07:00', 600, 120)],
      [30, makeRow('R0', 30, '2026-12-21T10:30:00+07:00', '2026-12-21T10:40:00+07:00', 600, 120)],
    ]);
    const eqRes = analyzeRouteComparison('R0', exactEqualTravel, '2026-12-21T10:00:00+07:00', false, null);
    expect(eqRes.rows[1].deltaSummary).toBe('Muộn hơn khoảng 15 phút. Thời gian chạy như nhau.');
  });

  it('rejects malformed DK7.2 payloads flagged by Codex (arrive < depart, allowed_modes null, source wrong)', () => {
    const snap = snapshots['motorcycle|2026-12-21T17:00:00+07:00'];
    const routes = snap.display_routes as DisplayRoute[];

    // source="wrong"
    expect(() =>
      validateDk72Response({ ...snap.dk72_response, source: 'wrong' }, routes, 'motorcycle'),
    ).toThrow();

    // allowed_modes=null
    expect(() =>
      validateDk72Response(
        snap.dk72_response,
        routes.map((r) => ({ ...r, allowed_modes: null as unknown as string[] })),
        'motorcycle',
      ),
    ).toThrow();

    // arrive_at (12:00) earlier than depart_at (17:00)
    expect(() =>
      validateDk72Response(
        {
          ...snap.dk72_response,
          results: snap.dk72_response.results.map((r, i) =>
            i === 0 ? { ...r, arrive_at: '2026-12-21T12:00:00+07:00' } : r,
          ),
        },
        routes,
        'motorcycle',
      ),
    ).toThrow();

    // depart_at misaligned with expected as_of
    expect(() =>
      validateDk72Response(
        snap.dk72_response,
        routes,
        'motorcycle',
        '2026-12-21T18:00:00+07:00',
      ),
    ).toThrow();

    // arrive_at far from depart_at + travel_s
    expect(() =>
      validateDk72Response(
        {
          ...snap.dk72_response,
          results: snap.dk72_response.results.map((r, i) =>
            i === 0 ? { ...r, arrive_at: '2026-12-21T17:45:00+07:00' } : r,
          ),
        },
        routes,
        'motorcycle',
      ),
    ).toThrow();
  });

  it('validates overnight 23:50 snapshot cleanly and maps friendly route names', () => {
    const snap = snapshots['motorcycle|2026-12-21T23:50:00+07:00'];
    const validated = validateDk72Response(
      snap.dk72_response,
      snap.display_routes as DisplayRoute[],
      'motorcycle',
      '2026-12-21T23:50:00+07:00',
    );
    const analysis = analyzeRouteComparison(
      'R0',
      validated.byRouteLead.get('R0')!,
      '2026-12-21T23:50:00+07:00',
      true,
      null,
    );
    expect(analysis.rows[1].departDayDelta).toBe(1);
    expect(analysis.rows[1].arriveDayDelta).toBe(1);
    expect(getRouteDisplayName('R0', 0)).toBe('Tuyến 1');
    expect(getRouteDisplayName('R1', 1)).toBe('Tuyến 2');
    expect(formatDurationVi(0)).toBe('0 phút');
    expect(formatDurationVi(40.376)).toBe('<1 phút');
  });
});

describe('Leaflet route integrity before rendering', () => {
  const snap = snapshots['motorcycle|2026-12-21T17:00:00+07:00'];
  const routes = snap.display_routes as DisplayRoute[];
  it.each<[string, Record<string, unknown>]>([
    ['missing A', { origin: null }],
    ['wrong B', { destination: routes[0].origin }],
    ['non-numeric coordinate', { coordinates: [routes[0].coordinates[0], [null, 10], ...routes[0].coordinates.slice(1)] }],
  ])('rejects %s', (_, change) => {
    expect(() => validateDk72Response(snap.dk72_response,
      [{ ...routes[0], ...change }, ...routes.slice(1)], 'motorcycle')).toThrow();
  });
});
