import { describe, expect, it } from 'vitest';
import {
  computeDefaultDeadlineDate,
  evaluateDeadline,
  formatHumanGapVi,
  formatShortDateVi,
} from '../deadline';
import snapshots from '../../data/m1PythonSnapshots.json';
import type { DK72ResultRow } from '../types';

describe('deadline comparison (M1.1 + M1.1.1 date regressions)', () => {
  it('matches Codex reference table for R0 motorcycle 17:00 vs deadline 17:25', () => {
    const snap = snapshots['motorcycle|2026-12-21T17:00:00+07:00'];
    const r0 = snap.dk72_response.results.filter((r) => r.route_id === 'R0') as DK72ResultRow[];
    const deadline = '2026-12-21T17:25:00+07:00';
    const base = '2026-12-21T17:00:00+07:00';

    const e0 = evaluateDeadline(r0.find((r) => r.lead_min === 0)!, deadline, base);
    const e15 = evaluateDeadline(r0.find((r) => r.lead_min === 15)!, deadline, base);
    const e30 = evaluateDeadline(r0.find((r) => r.lead_min === 30)!, deadline, base);

    expect(e0.status).toBe('early');
    expect(e0.deadlineDateLabel).toBeNull();
    expect(e15.status).toBe('early');
    expect(e15.rowLabel).toBe('Kịp · dư 7 phút');
    expect(e15.heroSentence).toBe('Kịp giờ hẹn 17:25, còn khoảng 7 phút.');
    expect(e30.status).toBe('late');
    expect(e30.rowLabel).toBe('Trễ 8 phút');
    expect(e30.heroSentence).toBe('Trễ khoảng 8 phút so với hẹn 17:25.');
  });

  it('handles exact on-time, sub-minute early, and sub-minute late', () => {
    const baseRow: DK72ResultRow = {
      route_id: 'R0',
      lead_min: 0,
      depart_at: '2026-12-21T17:00:00+07:00',
      arrive_at: '2026-12-21T17:25:00+07:00',
      length_m: 1000,
      travel_s: 1500,
      heavy_s: 0,
      eta_low_s: null,
      eta_high_s: null,
    };

    expect(evaluateDeadline(baseRow, '2026-12-21T17:25:00+07:00').rowLabel).toBe('Đúng giờ');
    expect(evaluateDeadline(baseRow, '2026-12-21T17:25:30+07:00').heroSentence).toContain(
      'sớm dưới 1 phút',
    );
    expect(evaluateDeadline(baseRow, '2026-12-21T17:24:30+07:00').heroSentence).toContain(
      'Trễ dưới 1 phút',
    );
  });

  it('handles overnight rollover cleanly (23:50 + deadline 00:15 next day)', () => {
    const snap = snapshots['motorcycle|2026-12-21T23:50:00+07:00'];
    const r0 = snap.dk72_response.results.filter((r) => r.route_id === 'R0') as DK72ResultRow[];
    const base = '2026-12-21T23:50:00+07:00';
    expect(computeDefaultDeadlineDate(base, '00:15')).toBe('2026-12-22');

    const deadline = '2026-12-22T00:15:00+07:00';
    const e15 = evaluateDeadline(r0.find((r) => r.lead_min === 15)!, deadline, base);
    const e30 = evaluateDeadline(r0.find((r) => r.lead_min === 30)!, deadline, base);
    expect(e15.status).toBe('early');
    expect(e15.deadlineDateLabel).toBe('22/12');
    expect(e15.heroSentence).toContain('00:15 ngày 22/12 (+1 ngày)');
    expect(e30.status).toBe('late');
  });

  it('explains past deadlines with explicit date and readable hours (no "Trễ 417 phút")', () => {
    const baseRow: DK72ResultRow = {
      route_id: 'R0',
      lead_min: 0,
      depart_at: '2026-12-27T17:00:00+07:00',
      arrive_at: '2026-12-27T17:02:51+07:00',
      length_m: 1039.9,
      travel_s: 171.412,
      heavy_s: 41.436,
      eta_low_s: null,
      eta_high_s: null,
    };

    const sameDayPast = evaluateDeadline(
      baseRow,
      '2026-12-27T10:03:00+07:00',
      '2026-12-27T17:00:00+07:00',
    );
    expect(sameDayPast.isPastDeparture).toBe(true);
    expect(sameDayPast.status).toBe('late');
    expect(sameDayPast.rowLabel).toBe('Đã qua');
    expect(sameDayPast.heroSentence).toContain('10:03 ngày 27/12 đã qua trước giờ xuất phát');
    expect(sameDayPast.heroSentence).not.toContain('417 phút');
    expect(sameDayPast.heroSentence).toContain('7 giờ');

    const prevDayPast = evaluateDeadline(
      baseRow,
      '2026-12-26T17:00:00+07:00',
      '2026-12-27T17:00:00+07:00',
    );
    expect(prevDayPast.isPastDeparture).toBe(true);
    expect(prevDayPast.rowLabel).toBe('Đã qua (26/12)');
    expect(prevDayPast.heroSentence).toContain('26/12');
    expect(prevDayPast.heroSentence).toContain('1 ngày');
  });

  it('handles multi-day future deadline (27/12 vs 29/12 17:28) cleanly', () => {
    const baseRow: DK72ResultRow = {
      route_id: 'R0',
      lead_min: 0,
      depart_at: '2026-12-27T17:00:00+07:00',
      arrive_at: '2026-12-27T17:02:51+07:00',
      length_m: 1039.9,
      travel_s: 171.412,
      heavy_s: 41.436,
      eta_low_s: null,
      eta_high_s: null,
    };
    const res = evaluateDeadline(
      baseRow,
      '2026-12-29T17:28:00+07:00',
      '2026-12-27T17:00:00+07:00',
    );
    expect(res.status).toBe('early');
    expect(res.deadlineDayDelta).toBe(2);
    expect(res.deadlineDateLabel).toBe('29/12');
    expect(res.rowLabel).toBe('Kịp (29/12)');
    expect(res.heroSentence).toContain('17:28 ngày 29/12');
    expect(res.heroSentence).toContain('2 ngày');
  });

  it('rolls over month-end and year-end dates properly and shows year when different', () => {
    expect(computeDefaultDeadlineDate('2026-11-30T23:50:00+07:00', '00:15')).toBe('2026-12-01');
    expect(computeDefaultDeadlineDate('2026-12-31T23:50:00+07:00', '00:15')).toBe('2027-01-01');
    expect(formatShortDateVi('2027-01-01', '2026-12-31')).toBe('01/01/2027');
    expect(formatShortDateVi('2026-12-29', '2026-12-27')).toBe('29/12');
    expect(formatHumanGapVi(417 * 60)).toBe('6 giờ 57 phút');
  });

  it('handles all-early and all-late deadlines', () => {
    const snap = snapshots['motorcycle|2026-12-21T17:00:00+07:00'];
    const r0 = snap.dk72_response.results.filter((r) => r.route_id === 'R0') as DK72ResultRow[];
    expect(
      r0.every((r) => evaluateDeadline(r, '2026-12-21T18:00:00+07:00').status === 'early'),
    ).toBe(true);
    expect(
      r0.every((r) => evaluateDeadline(r, '2026-12-21T17:01:00+07:00').status === 'late'),
    ).toBe(true);
  });
});
