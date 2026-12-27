import { describe, expect, it } from 'vitest';
import { computeDefaultDeadlineDate, evaluateDeadline } from '../deadline';
import snapshots from '../../data/m1PythonSnapshots.json';
import type { DK72ResultRow } from '../types';

describe('deadline comparison (M1.1 Vòng 3)', () => {
  it('matches Codex reference table for R0 motorcycle 17:00 vs deadline 17:25', () => {
    const snap = snapshots['motorcycle|2026-12-21T17:00:00+07:00'];
    const r0 = snap.dk72_response.results.filter((r) => r.route_id === 'R0') as DK72ResultRow[];
    const deadline = '2026-12-21T17:25:00+07:00';
    const base = '2026-12-21T17:00:00+07:00';

    const e0 = evaluateDeadline(r0.find((r) => r.lead_min === 0)!, deadline, base);
    const e15 = evaluateDeadline(r0.find((r) => r.lead_min === 15)!, deadline, base);
    const e30 = evaluateDeadline(r0.find((r) => r.lead_min === 30)!, deadline, base);

    expect(e0.status).toBe('early');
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
    expect(e15.heroSentence).toContain('00:15 (+1 ngày)');
    expect(e30.status).toBe('late');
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
