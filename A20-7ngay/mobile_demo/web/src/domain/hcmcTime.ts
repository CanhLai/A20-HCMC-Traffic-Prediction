export const HCMC_TIMEZONE = 'Asia/Ho_Chi_Minh';
export const HCMC_OFFSET = '+07:00';

export interface HcmcNowParts {
  year: number;
  month: number;
  day: number;
  hour: number;
  minute: number;
  second: number;
  isoDate: string;
  hhmm: string;
  isoWithOffset: string;
}

function pad2(n: number): string {
  return String(Math.floor(Math.abs(n))).padStart(2, '0');
}

export function getNowHcmcParts(referenceDate: Date = new Date()): HcmcNowParts {
  const formatter = new Intl.DateTimeFormat('en-GB', {
    timeZone: HCMC_TIMEZONE,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hourCycle: 'h23',
  });
  const parts = formatter.formatToParts(referenceDate);
  const pick = (type: Intl.DateTimeFormatPartTypes) =>
    Number(parts.find((p) => p.type === type)?.value ?? '0');

  const year = pick('year');
  const month = pick('month');
  const day = pick('day');
  const hour = pick('hour');
  const minute = pick('minute');
  const second = pick('second');
  const isoDate = `${year}-${pad2(month)}-${pad2(day)}`;
  const hhmm = `${pad2(hour)}:${pad2(minute)}`;
  return {
    year,
    month,
    day,
    hour,
    minute,
    second,
    isoDate,
    hhmm,
    isoWithOffset: `${isoDate}T${hhmm}:${pad2(second)}${HCMC_OFFSET}`,
  };
}

function addDaysToIsoDate(isoDate: string, days: number): string {
  const [y, m, d] = isoDate.split('-').map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d + days));
  return `${dt.getUTCFullYear()}-${pad2(dt.getUTCMonth() + 1)}-${pad2(dt.getUTCDate())}`;
}

export function parseHhmm(hhmm: string): { hour: number; minute: number } | null {
  const match = /^(\d{2}):(\d{2})$/.exec(hhmm.trim());
  if (!match) return null;
  const hour = Number(match[1]);
  const minute = Number(match[2]);
  if (hour < 0 || hour > 23 || minute < 0 || minute > 59) return null;
  return { hour, minute };
}

export function isTimePastTodayHcmc(hhmm: string, nowParts: HcmcNowParts = getNowHcmcParts()): boolean {
  const parsed = parseHhmm(hhmm);
  if (!parsed) return false;
  const chosenMin = parsed.hour * 60 + parsed.minute;
  const nowMin = nowParts.hour * 60 + nowParts.minute;
  return chosenMin < nowMin;
}

export function buildHcmcIso(
  hhmm: string,
  dayOffset: 0 | 1,
  nowParts: HcmcNowParts = getNowHcmcParts(),
): string {
  const parsed = parseHhmm(hhmm);
  if (!parsed) {
    throw new Error('Giờ xuất phát không hợp lệ');
  }
  const dateStr = dayOffset === 1 ? addDaysToIsoDate(nowParts.isoDate, 1) : nowParts.isoDate;
  return `${dateStr}T${pad2(parsed.hour)}:${pad2(parsed.minute)}:00${HCMC_OFFSET}`;
}

/**
 * Extracts wall-clock date/time directly from an ISO 8601 string with +07:00 offset
 * (or falls back to Asia/Ho_Chi_Minh conversion), avoiding host local timezone drift.
 */
export function parseIsoInHcmc(iso: string): { isoDate: string; hhmm: string; epochMs: number } {
  const epochMs = Date.parse(iso);
  if (!Number.isFinite(epochMs)) {
    throw new Error('Mốc thời gian ISO 8601 không hợp lệ');
  }
  const explicit = /^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})(?::\d{2}(?:\.\d+)?)?\+07:00$/.exec(iso);
  if (explicit) {
    return {
      isoDate: explicit[1],
      hhmm: explicit[2],
      epochMs,
    };
  }
  const parts = getNowHcmcParts(new Date(epochMs));
  return {
    isoDate: parts.isoDate,
    hhmm: parts.hhmm,
    epochMs,
  };
}

export function dayDeltaBetweenIsoDates(baseDate: string, targetDate: string): number {
  const [by, bm, bd] = baseDate.split('-').map(Number);
  const [ty, tm, td] = targetDate.split('-').map(Number);
  const baseUtc = Date.UTC(by, bm - 1, bd);
  const targetUtc = Date.UTC(ty, tm - 1, td);
  return Math.round((targetUtc - baseUtc) / 86_400_000);
}

export function addMinutesToHcmcIso(baseIso: string, minutes: number): string {
  const epoch = Date.parse(baseIso);
  if (!Number.isFinite(epoch)) {
    throw new Error('Mốc thời gian gốc không hợp lệ');
  }
  const shifted = getNowHcmcParts(new Date(epoch + minutes * 60_000));
  return shifted.isoWithOffset;
}

export interface DeparturePreviewSlot {
  leadMin: 0 | 15 | 30;
  hhmm: string;
  dayDelta: number;
}

export function previewThreeDepartures(asOfIso: string): DeparturePreviewSlot[] {
  const base = parseIsoInHcmc(asOfIso);
  return ([0, 15, 30] as const).map((leadMin) => {
    const shiftedIso = addMinutesToHcmcIso(asOfIso, leadMin);
    const parsed = parseIsoInHcmc(shiftedIso);
    return {
      leadMin,
      hhmm: parsed.hhmm,
      dayDelta: dayDeltaBetweenIsoDates(base.isoDate, parsed.isoDate),
    };
  });
}
