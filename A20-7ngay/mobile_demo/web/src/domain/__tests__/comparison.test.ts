import { describe, expect, it } from 'vitest';
import {
  analyzeRouteComparison,
  formatDurationVi,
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

describe('comparison (U06 + DK7.2 validation)', () => {
  it('matches Section 3 layout example delta and distinct metric winners', () => {
    const map = new Map<0 | 15 | 30, DK72ResultRow>([
      [0, makeRow('R0', 0, '2026-12-21T17:00:00+07:00', '2026-12-21T17:32:00+07:00', 1920, 540)],
      [15, makeRow('R0', 15, '2026-12-21T17:15:00+07:00', '2026-12-21T17:38:00+07:00', 1380, 240)],
      [30, makeRow('R0', 30, '2026-12-21T17:30:00+07:00', '2026-12-21T17:50:00+07:00', 1200, 120)],
    ]);

    const res = analyzeRouteComparison('R0', map, '2026-12-21T17:00:00+07:00', false, null);
    expect(res.rows[0].badges.map((b) => b.label)).toEqual(['Đến sớm nhất']);
    expect(res.rows[1].deltaSummary).toBe('Đi ít hơn 9 phút, đến muộn hơn 6 phút so với đi ngay');
    expect(res.rows[2].badges.map((b) => b.label)).toEqual(['Đi ngắn nhất', 'Ít ùn nặng nhất']);
    expect(res.adviceNote).toContain('chưa tự động khuyến nghị');
  });

  it('uses "mốc gốc" for future custom departure times', () => {
    const map = new Map<0 | 15 | 30, DK72ResultRow>([
      [0, makeRow('R0', 0, '2026-12-21T17:00:00+07:00', '2026-12-21T17:32:00+07:00', 1920, 540)],
      [15, makeRow('R0', 15, '2026-12-21T17:15:00+07:00', '2026-12-21T17:38:00+07:00', 1380, 240)],
      [30, makeRow('R0', 30, '2026-12-21T17:30:00+07:00', '2026-12-21T17:50:00+07:00', 1200, 120)],
    ]);
    const res = analyzeRouteComparison('R0', map, '2026-12-21T17:00:00+07:00', true, null);
    expect(res.rows[1].deltaSummary).toContain('so với mốc gốc');
  });

  it('handles 2-way ties and omits badges on 3-way ties', () => {
    const equalTravelHeavy = new Map<0 | 15 | 30, DK72ResultRow>([
      [0, makeRow('R0', 0, '2026-12-21T10:00:00+07:00', '2026-12-21T10:10:00+07:00', 600, 120)],
      [15, makeRow('R0', 15, '2026-12-21T10:15:00+07:00', '2026-12-21T10:25:00+07:00', 600, 120)],
      [30, makeRow('R0', 30, '2026-12-21T10:30:00+07:00', '2026-12-21T10:40:00+07:00', 600, 120)],
    ]);
    const partialTie = analyzeRouteComparison('R0', equalTravelHeavy, '2026-12-21T10:00:00+07:00', false, null);
    // Departure at 10:00 still arrives earliest; travel & heavy badges are omitted because all 3 tie
    expect(partialTie.rows[0].badges.map((b) => b.label)).toEqual(['Đến sớm nhất']);
    expect(partialTie.rows[1].badges).toEqual([]);
    expect(partialTie.rows[2].badges).toEqual([]);
    expect(partialTie.allEqualNote).toBe('Ba mốc có thời gian đi, thời gian ùn nặng như nhau.');

    const allThreeTie = new Map<0 | 15 | 30, DK72ResultRow>([
      [0, makeRow('R0', 0, '2026-12-21T10:00:00+07:00', '2026-12-21T10:40:00+07:00', 2400, 300)],
      [15, makeRow('R0', 15, '2026-12-21T10:15:00+07:00', '2026-12-21T10:40:00+07:00', 2400, 300)],
      [30, makeRow('R0', 30, '2026-12-21T10:30:00+07:00', '2026-12-21T10:40:00+07:00', 2400, 300)],
    ]);
    const allTie = analyzeRouteComparison('R0', allThreeTie, '2026-12-21T10:00:00+07:00', false, null);
    expect(allTie.rows.every((r) => r.badges.length === 0)).toBe(true);
    expect(allTie.allEqualNote).toBe('Ba mốc xuất phát có kết quả tương đương nhau.');

    const twoTieMap = new Map<0 | 15 | 30, DK72ResultRow>([
      [0, makeRow('R0', 0, '2026-12-21T10:00:00+07:00', '2026-12-21T10:10:00+07:00', 600, 60)],
      [15, makeRow('R0', 15, '2026-12-21T10:15:00+07:00', '2026-12-21T10:25:00+07:00', 600, 120)],
      [30, makeRow('R0', 30, '2026-12-21T10:30:00+07:00', '2026-12-21T10:42:00+07:00', 720, 60)],
    ]);
    const twoTie = analyzeRouteComparison('R0', twoTieMap, '2026-12-21T10:00:00+07:00', false, null);
    expect(twoTie.rows[0].badges.some((b) => b.isTie && b.label === 'Đồng hạng đi ngắn nhất')).toBe(true);
    expect(twoTie.rows[2].badges.some((b) => b.isTie && b.label === 'Đồng hạng ít ùn nặng nhất')).toBe(true);
  });

  it('compares raw unrounded seconds before formatting minutes', () => {
    const map = new Map<0 | 15 | 30, DK72ResultRow>([
      [0, makeRow('R0', 0, '2026-12-21T10:00:00+07:00', '2026-12-21T10:02:35+07:00', 155, 30)],
      [15, makeRow('R0', 15, '2026-12-21T10:15:00+07:00', '2026-12-21T10:17:31+07:00', 151, 45)],
      [30, makeRow('R0', 30, '2026-12-21T10:30:00+07:00', '2026-12-21T10:33:00+07:00', 180, 60)],
    ]);
    const res = analyzeRouteComparison('R0', map, '2026-12-21T10:00:00+07:00', false, null);
    // Both display as "3 phút" yet 151s beats 155s strictly
    expect(res.rows[0].travelText).toBe('3 phút');
    expect(res.rows[1].travelText).toBe('3 phút');
    expect(res.rows[1].badges.some((b) => b.metric === 'shortestTravel')).toBe(true);
    expect(res.rows[0].badges.some((b) => b.metric === 'shortestTravel')).toBe(false);
  });

  it('formats 0 vs <1 minute boundaries accurately', () => {
    expect(formatDurationVi(0)).toBe('0 phút');
    expect(formatDurationVi(0.5)).toBe('<1 phút');
    expect(formatDurationVi(40.376)).toBe('<1 phút');
    expect(formatDurationVi(59.9)).toBe('<1 phút');
    expect(formatDurationVi(60)).toBe('1 phút');
    expect(formatDurationVi(3600)).toBe('1 giờ');
    expect(formatDurationVi(3660)).toBe('1 giờ 1 phút');
  });

  it('marks +1 ngày accurately on real Python 23:50 overnight snapshot', () => {
    const snap = snapshots['motorcycle|2026-12-21T23:50:00+07:00'];
    const validated = validateDk72Response(
      snap.dk72_response,
      snap.display_routes as DisplayRoute[],
      'motorcycle',
    );
    const analysis = analyzeRouteComparison(
      'R0',
      validated.byRouteLead.get('R0')!,
      '2026-12-21T23:50:00+07:00',
      true,
      snap.dk72_response.advice,
    );
    expect(analysis.rows[0].departDayDelta).toBe(0);
    expect(analysis.rows[0].arriveDayDelta).toBe(0);
    expect(analysis.rows[0].heavyText).toBe('<1 phút');
    expect(analysis.rows[1].departDayDelta).toBe(1);
    expect(analysis.rows[1].arriveDayDelta).toBe(1);
    expect(analysis.rows[1].heavyText).toBe('0 phút');
    expect(analysis.rows[1].etaRangeText).toBeNull();
  });

  it('indexes out-of-order results strictly by (route_id, lead_min)', () => {
    const snap = snapshots['passenger|2026-12-21T16:45:00+07:00'];
    const shuffled = {
      ...snap.dk72_response,
      results: [...snap.dk72_response.results].reverse(),
    };
    const validated = validateDk72Response(
      shuffled,
      snap.display_routes as DisplayRoute[],
      'passenger',
    );
    expect(validated.byRouteLead.get('R0')?.get(0)?.lead_min).toBe(0);
    expect(validated.byRouteLead.get('R1')?.get(30)?.lead_min).toBe(30);
  });

  it('rejects malformed DK7.2 payloads cleanly', () => {
    const snap = snapshots['motorcycle|2026-12-21T17:00:00+07:00'];
    const routes = snap.display_routes as DisplayRoute[];

    // Wrong schema
    expect(() =>
      validateDk72Response({ ...snap.dk72_response, schema: 'DK7.1' }, routes),
    ).toThrow();

    // Missing row (lead 30 dropped)
    expect(() =>
      validateDk72Response(
        {
          ...snap.dk72_response,
          results: snap.dk72_response.results.filter((r) => !(r.route_id === 'R0' && r.lead_min === 30)),
        },
        routes,
      ),
    ).toThrow();

    // heavy_s > travel_s
    expect(() =>
      validateDk72Response(
        {
          ...snap.dk72_response,
          results: snap.dk72_response.results.map((r, i) =>
            i === 0 ? { ...r, heavy_s: r.travel_s + 10 } : r,
          ),
        },
        routes,
      ),
    ).toThrow();

    // Wrong allowed_modes
    expect(() =>
      validateDk72Response(
        snap.dk72_response,
        routes.map((r) => ({ ...r, allowed_modes: ['passenger'] })),
        'motorcycle',
      ),
    ).toThrow();
  });
});
