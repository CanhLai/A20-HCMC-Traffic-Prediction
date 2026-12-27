import { evaluateDeadline, formatShortDateVi } from '../domain/deadline';
import { parseIsoInHcmc } from '../domain/hcmcTime';
import type { AnalyzedRow } from '../domain/types';

interface DeadlineTimelineProps {
  rows: AnalyzedRow[];
  deadlineIso: string;
  baseAsOfIso: string;
  selectedLead: 0 | 15 | 30;
  onSelectLead: (lead: 0 | 15 | 30) => void;
}

export function DeadlineTimeline({
  rows,
  deadlineIso,
  baseAsOfIso,
  selectedLead,
  onSelectLead,
}: DeadlineTimelineProps) {
  const deadlineEpoch = Date.parse(deadlineIso);
  const depEpochs = rows.map((r) => Date.parse(r.row.depart_at));
  const arrEpochs = rows.map((r) => Date.parse(r.row.arrive_at));
  const minEpoch = Math.min(...depEpochs, deadlineEpoch);
  const maxEpoch = Math.max(...arrEpochs, deadlineEpoch);
  const span = Math.max(maxEpoch - minEpoch, 60_000 * 5);

  const pct = (epoch: number) => Math.max(0, Math.min(100, ((epoch - minEpoch) / span) * 100));
  const deadlinePct = pct(deadlineEpoch);
  const deadlineParts = parseIsoInHcmc(deadlineIso);
  const baseDateIso = parseIsoInHcmc(baseAsOfIso).isoDate;
  const deadlineClock = deadlineParts.hhmm;
  const deadlineHeaderLabel =
    deadlineParts.isoDate !== baseDateIso
      ? `${deadlineClock} ngày ${formatShortDateVi(deadlineParts.isoDate, baseDateIso)}`
      : deadlineClock;

  return (
    <div className="timeline-card" aria-label={`Dòng thời gian so với giờ hẹn ${deadlineHeaderLabel}`}>
      <div className="timeline-head">
        <span>So với giờ hẹn {deadlineHeaderLabel}</span>
        <span className="timeline-legend tabular">
          <span className="timeline-dot timeline-dot--early" aria-hidden="true" /> Kịp
          <span className="timeline-dot timeline-dot--late" aria-hidden="true" /> Trễ
        </span>
      </div>

      <div className="timeline-body">
        <div
          className="timeline-deadline-line"
          style={{ left: `calc(54px + (100% - 54px) * ${deadlinePct / 100})` }}
          aria-hidden="true"
        >
          <span className="timeline-deadline-label tabular">{deadlineClock}</span>
        </div>

        {rows.map((item) => {
          const evalRes = evaluateDeadline(item.row, deadlineIso, baseAsOfIso);
          const leftPct = pct(Date.parse(item.row.depart_at));
          const rightPct = pct(Date.parse(item.row.arrive_at));
          const widthPct = Math.max(4, rightPct - leftPct);

          return (
            <button
              key={item.leadMin}
              type="button"
              className={`timeline-row ${item.leadMin === selectedLead ? 'timeline-row--active' : ''}`}
              onClick={() => onSelectLead(item.leadMin)}
            >
              <span className="timeline-lead tabular">
                {item.leadMin === 0 ? 'Gốc' : `+${item.leadMin}p`}
              </span>
              <span className="timeline-track" aria-hidden="true">
                <span
                  className={`timeline-bar timeline-bar--${evalRes.status}`}
                  style={{ left: `${leftPct}%`, width: `${widthPct}%` }}
                />
              </span>
              <span className={`timeline-status timeline-status--${evalRes.status}`}>
                {evalRes.status === 'early' ? 'Kịp' : evalRes.status === 'on_time' ? 'Đúng giờ' : 'Trễ'}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
