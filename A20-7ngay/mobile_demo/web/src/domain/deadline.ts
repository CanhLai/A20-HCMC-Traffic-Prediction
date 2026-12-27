import { addMinutesToHcmcIso, dayDeltaBetweenIsoDates, parseHhmm, parseIsoInHcmc } from './hcmcTime';
import type { DK72ResultRow } from './types';

const STRICT_HCMC_ISO_RE =
  /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,6})?)?\+07:00$/;
const EPS_S = 1e-3;

export type DeadlineStatus = 'early' | 'on_time' | 'late';

export interface DeadlineEvaluation {
  status: DeadlineStatus;
  diffSeconds: number;
  deadlineClock: string;
  deadlineDayDelta: number;
  rowLabel: string;
  heroSentence: string;
}

export function buildDeadlineIso(dateIso: string, hhmm: string): string {
  const parsedDate = /^\d{4}-\d{2}-\d{2}$/.test(dateIso.trim());
  const parsedTime = parseHhmm(hhmm);
  if (!parsedDate || !parsedTime) {
    throw new Error('Ngày hoặc giờ hẹn không hợp lệ.');
  }
  const hh = String(parsedTime.hour).padStart(2, '0');
  const mm = String(parsedTime.minute).padStart(2, '0');
  return `${dateIso.trim()}T${hh}:${mm}:00+07:00`;
}

export function computeDefaultDeadlineDate(baseAsOfIso: string, deadlineHhmm: string): string {
  const base = parseIsoInHcmc(baseAsOfIso);
  const parsedTime = parseHhmm(deadlineHhmm);
  if (!parsedTime) return base.isoDate;
  const [bh, bm] = base.hhmm.split(':').map(Number);
  const baseMin = bh * 60 + bm;
  const targetMin = parsedTime.hour * 60 + parsedTime.minute;
  if (targetMin >= baseMin) {
    return base.isoDate;
  }
  // Roll to next HCMC calendar day when deadline clock is earlier than base departure clock.
  const [y, m, d] = base.isoDate.split('-').map(Number);
  const next = new Date(Date.UTC(y, m - 1, d + 1));
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${next.getUTCFullYear()}-${pad(next.getUTCMonth() + 1)}-${pad(next.getUTCDate())}`;
}

export function addMinutesToDeadline(baseAsOfIso: string, minutes: number): { dateIso: string; hhmm: string } {
  const shifted = addMinutesToHcmcIso(baseAsOfIso, minutes);
  const parsed = parseIsoInHcmc(shifted);
  return { dateIso: parsed.isoDate, hhmm: parsed.hhmm };
}

/**
 * Evaluates a single DK7.2 row's arrival timestamp against a full HCMC (+07:00) deadline.
 * Never adds wait time twice (uses arrive_at directly from DK7.2).
 */
export function evaluateDeadline(
  row: DK72ResultRow,
  deadlineIso: string,
  baseAsOfIso?: string,
): DeadlineEvaluation {
  if (!STRICT_HCMC_ISO_RE.test(deadlineIso)) {
    throw new Error('Giờ hẹn cần có múi giờ +07:00 hợp lệ.');
  }
  const arrEpoch = Date.parse(row.arrive_at);
  const deadlineEpoch = Date.parse(deadlineIso);
  if (!Number.isFinite(arrEpoch) || !Number.isFinite(deadlineEpoch)) {
    throw new Error('Không thể đối chiếu giờ hẹn không hợp lệ.');
  }
  const deadlineParts = parseIsoInHcmc(deadlineIso);
  const baseDate = baseAsOfIso ? parseIsoInHcmc(baseAsOfIso).isoDate : deadlineParts.isoDate;
  const deadlineDayDelta = dayDeltaBetweenIsoDates(baseDate, deadlineParts.isoDate);
  const clockWithDay =
    deadlineDayDelta > 0
      ? `${deadlineParts.hhmm} (+${deadlineDayDelta} ngày)`
      : deadlineParts.hhmm;

  const diffSeconds = (arrEpoch - deadlineEpoch) / 1000;

  if (Math.abs(diffSeconds) < EPS_S) {
    return {
      status: 'on_time',
      diffSeconds: 0,
      deadlineClock: deadlineParts.hhmm,
      deadlineDayDelta,
      rowLabel: 'Đúng giờ',
      heroSentence: `Đến đúng giờ hẹn ${clockWithDay}.`,
    };
  }

  if (diffSeconds < 0) {
    const marginS = -diffSeconds;
    if (marginS < 60) {
      return {
        status: 'early',
        diffSeconds,
        deadlineClock: deadlineParts.hhmm,
        deadlineDayDelta,
        rowLabel: 'Kịp · <1 phút',
        heroSentence: `Kịp giờ hẹn ${clockWithDay}, sớm dưới 1 phút.`,
      };
    }
    const mins = Math.round(marginS / 60);
    return {
      status: 'early',
      diffSeconds,
      deadlineClock: deadlineParts.hhmm,
      deadlineDayDelta,
      rowLabel: `Kịp · dư ${mins} phút`,
      heroSentence: `Kịp giờ hẹn ${clockWithDay}, còn khoảng ${mins} phút.`,
    };
  }

  const lateS = diffSeconds;
  if (lateS < 60) {
    return {
      status: 'late',
      diffSeconds,
      deadlineClock: deadlineParts.hhmm,
      deadlineDayDelta,
      rowLabel: 'Trễ <1 phút',
      heroSentence: `Trễ dưới 1 phút so với hẹn ${clockWithDay}.`,
    };
  }
  const mins = Math.round(lateS / 60);
  return {
    status: 'late',
    diffSeconds,
    deadlineClock: deadlineParts.hhmm,
    deadlineDayDelta,
    rowLabel: `Trễ ${mins} phút`,
    heroSentence: `Trễ khoảng ${mins} phút so với hẹn ${clockWithDay}.`,
  };
}
