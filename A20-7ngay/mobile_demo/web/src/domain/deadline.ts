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
  deadlineDateIso: string;
  deadlineDateLabel: string | null;
  deadlineDayDelta: number;
  isPastDeparture: boolean;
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
  // Roll to next HCMC calendar day (handles month-end & year-end via UTC date arithmetic).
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

/** Formats YYYY-MM-DD as DD/MM (or DD/MM/YYYY when the calendar year differs from baseDateIso). */
export function formatShortDateVi(targetDateIso: string, baseDateIso: string): string {
  const [ty, tm, td] = targetDateIso.split('-');
  const [by] = baseDateIso.split('-');
  if (ty && by && ty !== by) {
    return `${td}/${tm}/${ty}`;
  }
  return `${td}/${tm}`;
}

/** Formats large gaps into human-readable Vietnamese (avoids raw "417 phút" / "2905 phút"). */
export function formatHumanGapVi(absSeconds: number): string {
  if (absSeconds < 60) {
    return 'dưới 1 phút';
  }
  const totalMin = Math.round(absSeconds / 60);
  if (totalMin < 60) {
    return `${totalMin} phút`;
  }
  if (totalMin < 24 * 60) {
    const hours = Math.floor(totalMin / 60);
    const mins = totalMin % 60;
    return mins === 0 ? `${hours} giờ` : `${hours} giờ ${mins} phút`;
  }
  const days = Math.floor(totalMin / (24 * 60));
  const remHours = Math.round((totalMin % (24 * 60)) / 60);
  if (remHours >= 24) {
    return `${days + 1} ngày`;
  }
  return remHours === 0 ? `${days} ngày` : `${days} ngày ${remHours} giờ`;
}

function formatCompactGapVi(absSeconds: number): string {
  const totalMin = Math.round(absSeconds / 60);
  if (totalMin < 60) {
    return `${totalMin} phút`;
  }
  const hours = Math.floor(totalMin / 60);
  const mins = totalMin % 60;
  return mins === 0 ? `${hours}g` : `${hours}g ${mins}p`;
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
  const depEpoch = Date.parse(row.depart_at);
  const arrEpoch = Date.parse(row.arrive_at);
  const deadlineEpoch = Date.parse(deadlineIso);
  if (!Number.isFinite(depEpoch) || !Number.isFinite(arrEpoch) || !Number.isFinite(deadlineEpoch)) {
    throw new Error('Không thể đối chiếu giờ hẹn không hợp lệ.');
  }

  const deadlineParts = parseIsoInHcmc(deadlineIso);
  const baseDate = baseAsOfIso ? parseIsoInHcmc(baseAsOfIso).isoDate : deadlineParts.isoDate;
  const baseEpoch = baseAsOfIso ? Date.parse(baseAsOfIso) : depEpoch;
  const deadlineDayDelta = dayDeltaBetweenIsoDates(baseDate, deadlineParts.isoDate);
  const shortDate = formatShortDateVi(deadlineParts.isoDate, baseDate);
  const deadlineDateLabel = deadlineDayDelta !== 0 ? shortDate : null;
  // A deadline is "already past" only when it falls before the trip's base departure time (not merely before a +15/+30 wait option!).
  const isPastDeparture = Number.isFinite(baseEpoch)
    ? deadlineEpoch < baseEpoch
    : deadlineEpoch < depEpoch;

  let clockWithDate: string;
  if (deadlineDayDelta === 0) {
    clockWithDate = isPastDeparture
      ? `${deadlineParts.hhmm} ngày ${shortDate}`
      : deadlineParts.hhmm;
  } else if (deadlineDayDelta === 1) {
    clockWithDate = `${deadlineParts.hhmm} ngày ${shortDate} (+1 ngày)`;
  } else {
    clockWithDate = `${deadlineParts.hhmm} ngày ${shortDate}`;
  }

  const diffSeconds = (arrEpoch - deadlineEpoch) / 1000;

  if (isPastDeparture) {
    const lateS = diffSeconds;
    return {
      status: 'late',
      diffSeconds,
      deadlineClock: deadlineParts.hhmm,
      deadlineDateIso: deadlineParts.isoDate,
      deadlineDateLabel,
      deadlineDayDelta,
      isPastDeparture: true,
      rowLabel: deadlineDateLabel ? `Đã qua (${deadlineDateLabel})` : 'Đã qua',
      heroSentence: `Giờ hẹn ${deadlineParts.hhmm} ngày ${shortDate} đã qua trước giờ xuất phát (trễ khoảng ${formatHumanGapVi(lateS)}).`,
    };
  }

  if (Math.abs(diffSeconds) < EPS_S) {
    return {
      status: 'on_time',
      diffSeconds: 0,
      deadlineClock: deadlineParts.hhmm,
      deadlineDateIso: deadlineParts.isoDate,
      deadlineDateLabel,
      deadlineDayDelta,
      isPastDeparture: false,
      rowLabel: 'Đúng giờ',
      heroSentence: `Đến đúng giờ hẹn ${clockWithDate}.`,
    };
  }

  if (diffSeconds < 0) {
    const marginS = -diffSeconds;
    if (marginS < 60) {
      return {
        status: 'early',
        diffSeconds,
        deadlineClock: deadlineParts.hhmm,
        deadlineDateIso: deadlineParts.isoDate,
        deadlineDateLabel,
        deadlineDayDelta,
        isPastDeparture: false,
        rowLabel: 'Kịp · <1 phút',
        heroSentence: `Kịp giờ hẹn ${clockWithDate}, sớm dưới 1 phút.`,
      };
    }
    const rowLabel =
      marginS < 3600
        ? `Kịp · dư ${Math.round(marginS / 60)} phút`
        : deadlineDateLabel
          ? `Kịp (${deadlineDateLabel})`
          : `Kịp · dư ${formatCompactGapVi(marginS)}`;
    return {
      status: 'early',
      diffSeconds,
      deadlineClock: deadlineParts.hhmm,
      deadlineDateIso: deadlineParts.isoDate,
      deadlineDateLabel,
      deadlineDayDelta,
      isPastDeparture: false,
      rowLabel,
      heroSentence: `Kịp giờ hẹn ${clockWithDate}, còn khoảng ${formatHumanGapVi(marginS)}.`,
    };
  }

  const lateS = diffSeconds;
  if (lateS < 60) {
    return {
      status: 'late',
      diffSeconds,
      deadlineClock: deadlineParts.hhmm,
      deadlineDateIso: deadlineParts.isoDate,
      deadlineDateLabel,
      deadlineDayDelta,
      isPastDeparture: false,
      rowLabel: 'Trễ <1 phút',
      heroSentence: `Trễ dưới 1 phút so với hẹn ${clockWithDate}.`,
    };
  }
  return {
    status: 'late',
    diffSeconds,
    deadlineClock: deadlineParts.hhmm,
    deadlineDateIso: deadlineParts.isoDate,
    deadlineDateLabel,
    deadlineDayDelta,
    isPastDeparture: false,
    rowLabel: `Trễ ${formatCompactGapVi(lateS)}`,
    heroSentence: `Trễ khoảng ${formatHumanGapVi(lateS)} so với hẹn ${clockWithDate}.`,
  };
}
