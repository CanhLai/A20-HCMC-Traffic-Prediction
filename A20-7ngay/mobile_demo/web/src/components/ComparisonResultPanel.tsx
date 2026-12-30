import { useMemo } from 'react';
import { Bike, CalendarClock, Car, Clock, Info, X } from 'lucide-react';
import {
  formatDistanceKmVi,
  formatSignedSecondsVi,
  getRouteDisplayName,
} from '../domain/comparison';
import { evaluateDeadline, formatShortDateVi } from '../domain/deadline';
import { getNowHcmcParts, parseIsoInHcmc } from '../domain/hcmcTime';
import type {
  DK72Response,
  DemoScenarioSummary,
  DisplayRoute,
  RouteComparisonAnalysis,
  TimeMode,
  UiSourceInfo,
  VehicleMode,
} from '../domain/types';
import { DeadlineTimeline } from './DeadlineTimeline';

interface ComparisonResultPanelProps {
  uiSource: UiSourceInfo;
  dk72: DK72Response;
  routes: DisplayRoute[];
  routeLengthsM: Record<string, number>;
  activeRouteId: string;
  selectedLead: 0 | 15 | 30;
  analysis: RouteComparisonAnalysis;
  committedMode: VehicleMode;
  committedTimeMode: TimeMode;
  committedAsOfIso: string;
  draftMode: VehicleMode;
  isLoadingUpdate: boolean;
  deadlineIso: string | null;
  demoScenarios?: DemoScenarioSummary[];
  activeScenarioId?: string | null;
  demoWarning?: string;
  onSelectScenario?: (scenarioId: string | null) => void;
  onSelectRoute: (routeId: string) => void;
  onSelectLead: (lead: 0 | 15 | 30) => void;
  onDraftModeChange: (mode: VehicleMode) => void;
  onOpenTimePicker: () => void;
  onOpenDeadline: () => void;
  onClearDeadline: () => void;
  onCancelUpdate: () => void;
}

export function ComparisonResultPanel({
  uiSource,
  dk72,
  routes,
  routeLengthsM,
  activeRouteId,
  selectedLead,
  analysis,
  committedMode,
  committedTimeMode,
  committedAsOfIso,
  draftMode,
  isLoadingUpdate,
  deadlineIso,
  demoScenarios = [],
  activeScenarioId = null,
  demoWarning,
  onSelectScenario,
  onSelectRoute,
  onSelectLead,
  onDraftModeChange,
  onOpenTimePicker,
  onOpenDeadline,
  onClearDeadline,
  onCancelUpdate,
}: ComparisonResultPanelProps) {
  const selectedRow =
    analysis.rows.find((item) => item.leadMin === selectedLead) ?? analysis.rows[0];
  const baselineRow = analysis.rows[0];

  const committedVehicleLabel = committedMode === 'motorcycle' ? 'Xe máy' : 'Ô tô';
  const draftVehicleLabel = draftMode === 'motorcycle' ? 'Xe máy' : 'Ô tô';
  const baseClock = parseIsoInHcmc(committedAsOfIso).hhmm;
  const activeRouteIdx = Math.max(
    0,
    routes.findIndex((r) => r.route_id === activeRouteId),
  );
  const activeRouteLabel = getRouteDisplayName(activeRouteId, activeRouteIdx);

  const deadlineByLead = useMemo(() => {
    const map = new Map<0 | 15 | 30, ReturnType<typeof evaluateDeadline>>();
    if (!deadlineIso) return map;
    for (const item of analysis.rows) {
      map.set(item.leadMin, evaluateDeadline(item.row, deadlineIso, committedAsOfIso));
    }
    return map;
  }, [analysis.rows, deadlineIso, committedAsOfIso]);

  const selectedDeadline = deadlineByLead.get(selectedRow.leadMin) ?? null;
  const baseDateIso = parseIsoInHcmc(committedAsOfIso).isoDate;
  const today = getNowHcmcParts().isoDate;
  const departureDate = baseDateIso !== today ? formatShortDateVi(baseDateIso, today) : null;
  const deadlineParts = deadlineIso ? parseIsoInHcmc(deadlineIso) : null;
  const deadlineClock = deadlineParts?.hhmm ?? null;
  const deadlineDateSuffix =
    deadlineParts && deadlineParts.isoDate !== baseDateIso
      ? formatShortDateVi(deadlineParts.isoDate, baseDateIso)
      : null;
  const deadlineButtonText = deadlineClock
    ? deadlineDateSuffix
      ? `${deadlineClock} · ${deadlineDateSuffix}`
      : deadlineClock
    : null;

  const heroAnswerText = selectedDeadline
    ? selectedDeadline.heroSentence
    : selectedRow.leadMin === 0
      ? `Xuất phát ${selectedRow.departClock} (${committedVehicleLabel}). Chạm +15 hoặc +30 để so.`
      : selectedRow.deltaSummary ?? '';

  const travelDeltaRawS = selectedRow.row.travel_s - baselineRow.row.travel_s;
  const appMode =
    uiSource.app_mode ??
    (uiSource.route_source_kind === 'probe' ? 'LIVE_ROUTE_PROBE' : 'SAMPLE');
  const isFixtureMode = uiSource.route_source_kind === 'fixture';
  const showScenarioDropdown = isFixtureMode && demoScenarios.length > 0 && Boolean(onSelectScenario);
  const warningText =
    demoWarning ||
    'Đây là tuyến hình học giả định, không phải đường thật. ETA/ùn tắc chỉ minh họa, không dùng dẫn đường.';

  return (
    <div
      className="results-stack"
      data-app-mode={appMode}
      data-source={dk72.source}
      data-scenario-id={activeScenarioId ?? ''}
      data-committed-mode={committedMode}
      data-committed-route={activeRouteId}
    >
      {/* Compact loading bar keeps committed vehicle label/data honest while fetching an update */}
      {isLoadingUpdate && (
        <div className="update-loading-bar" role="status" aria-live="polite">
          <span className="spinner spinner--dark" aria-hidden="true" />
          <span className="update-loading-text">
            Đang tính cho {draftVehicleLabel}… Bảng vẫn là kết quả trước.
          </span>
          <button
            type="button"
            className="update-cancel-btn"
            onClick={onCancelUpdate}
          >
            Hủy
          </button>
        </div>
      )}

      {/* Row 1: Route switcher ("Tuyến 1 / Tuyến 2") + compact scenario switcher in SAME row when legacy fixture */}
      {routes.length > 1 && (
        <div className="route-switcher-row">
          <div className="route-switcher" role="radiogroup" aria-label="Chọn tuyến đường">
            {routes.map((route, idx) => {
              const len = routeLengthsM[route.route_id];
              const displayName = getRouteDisplayName(route.route_id, idx);
              return (
                <button
                  key={route.route_id}
                  type="button"
                  role="radio"
                  data-route-id={route.route_id}
                  aria-checked={route.route_id === activeRouteId}
                  className="route-tab"
                  onClick={() => onSelectRoute(route.route_id)}
                >
                  {displayName}
                  {len ? ` · ${formatDistanceKmVi(len)}` : ''}
                </button>
              );
            })}
          </div>
          {showScenarioDropdown && onSelectScenario && (
            <select
              className="scenario-select scenario-select--inline"
              aria-label="Đổi kịch bản trong 10 tuyến mô phỏng"
              value={activeScenarioId ?? ''}
              onChange={(e) => onSelectScenario(e.target.value || null)}
            >
              <option value="">Mẫu 2 tuyến</option>
              {demoScenarios.map((sc) => (
                <option key={sc.id} value={sc.id}>
                  {sc.id} · {sc.label}
                </option>
              ))}
            </select>
          )}
        </div>
      )}

      {/* Scenario switcher + continuous warning above the fold when viewing one of the 10 synthetic routes */}
      {routes.length === 1 && showScenarioDropdown && activeScenarioId && onSelectScenario && (
        <>
          <div className="scenario-switcher-row">
            <label htmlFor="result-scenario-select" className="sr-only">
              Đổi kịch bản trong 10 tuyến mô phỏng
            </label>
            <select
              id="result-scenario-select"
              className="scenario-select scenario-select--compact"
              aria-label="Đổi kịch bản trong 10 tuyến mô phỏng"
              value={activeScenarioId}
              onChange={(e) => onSelectScenario(e.target.value || null)}
            >
              {dk72.source !== 'synthetic' && <option value="">Tuyến mẫu 2 nhánh (R0/R1)</option>}
              {demoScenarios.map((sc) => (
                <option key={sc.id} value={sc.id}>
                  {sc.id} · {sc.label}
                </option>
              ))}
            </select>
          </div>
          {dk72.source !== 'synthetic' && (
            <p className="synthetic-warning-banner" role="note">{warningText}</p>
          )}
        </>
      )}

      {/* Row 2: One-handed quick controls (vehicle + base time + deadline) */}
      <div className="quick-toolbar">
        <div className="segmented segmented--compact" role="radiogroup" aria-label="Chọn phương tiện">
          <button
            type="button"
            role="radio"
            aria-checked={committedMode === 'motorcycle'}
            className="segmented-option segmented-option--compact"
            onClick={() => onDraftModeChange('motorcycle')}
          >
            <Bike size={15} aria-hidden="true" />
            <span>Xe máy</span>
          </button>
          <button
            type="button"
            role="radio"
            aria-checked={committedMode === 'passenger'}
            className="segmented-option segmented-option--compact"
            onClick={() => onDraftModeChange('passenger')}
          >
            <Car size={15} aria-hidden="true" />
            <span>Ô tô</span>
          </button>
        </div>

        <button
          type="button"
          className="toolbar-chip tabular"
          onClick={onOpenTimePicker}
          aria-label={`Đổi giờ xuất phát (hiện tại ${baseClock} ${departureDate ?? "hôm nay"})`}
        >
          <Clock size={14} aria-hidden="true" />
          <span>{committedTimeMode === 'now' ? `Ngay ${baseClock}` : baseClock}{departureDate && <span className="toolbar-date">{departureDate}</span>}</span>
        </button>

        {deadlineClock ? (
          <div className="toolbar-deadline-group" data-deadline-iso={deadlineIso ?? ''}>
            <button
              type="button"
              className="toolbar-chip toolbar-chip--active tabular"
              onClick={onOpenDeadline}
              aria-label={`Đổi giờ hẹn (hiện tại ${deadlineButtonText})`}
            >
              <CalendarClock size={14} aria-hidden="true" />
              <span>{deadlineClock}{deadlineDateSuffix && <span className="toolbar-date">{deadlineDateSuffix}</span>}</span>
            </button>
            <button
              type="button"
              className="toolbar-chip-clear"
              onClick={onClearDeadline}
              aria-label="Xóa giờ hẹn"
            >
              <X size={13} aria-hidden="true" />
            </button>
          </div>
        ) : (
          <button
            type="button"
            className="toolbar-chip"
            onClick={onOpenDeadline}
            aria-label="Đặt giờ hẹn đến nơi"
          >
            <CalendarClock size={14} aria-hidden="true" />
            <span>Hẹn giờ</span>
          </button>
        )}
      </div>

      {/* Arrival-first hero answer with fixed height slot so 3 rows never shift */}
      <div className={`result-hero ${isLoadingUpdate ? 'result-hero--dimmed' : ''}`}>
        <div className="hero-top-line">
          <div className="hero-arrive tabular">
            Đến {selectedRow.arriveClock}
            {selectedRow.arriveDayDelta > 0 && (
              <span className="next-day-tag">+{selectedRow.arriveDayDelta} ngày</span>
            )}
          </div>
          <div className="hero-metrics tabular">
            <span>{committedVehicleLabel}</span>
            <span>· Chạy {selectedRow.travelText}</span>
            <span>· Ùn {selectedRow.heavyText}</span>
          </div>
        </div>
        <p
          className={`hero-answer ${
            selectedDeadline
              ? `hero-answer--${selectedDeadline.status}`
              : 'hero-answer--neutral'
          }`}
          aria-live="polite"
        >
          {heroAnswerText}
        </p>
      </div>

      {/* 3 tappable comparison rows (always fit cleanly inside half snap!) */}
      <div className={`compare-section ${isLoadingUpdate ? 'result-hero--dimmed' : ''}`}>
        <div className="compare-header-v2" aria-hidden="true">
          <span>Xuất phát</span>
          <span>Đến nơi</span>
          <span>Chạy</span>
          <span>Ùn nặng</span>
        </div>

        <div className="compare-list-v2" role="radiogroup" aria-label="So sánh 3 mốc giờ xuất phát">
          {analysis.rows.map((item) => {
            const leadText =
              item.leadMin === 0
                ? committedTimeMode === 'now'
                  ? 'Đi ngay'
                  : 'Mốc gốc'
                : `+${item.leadMin} phút`;
            const dEval = deadlineByLead.get(item.leadMin);

            return (
              <button
                key={item.leadMin}
                type="button"
                role="radio"
                aria-label={`${leadText}, đi ${item.departClock}${item.departDayDelta ? ' ngày hôm sau' : ''}, đến ${item.arriveClock}${item.arriveDayDelta ? ' ngày hôm sau' : ''}, chạy ${item.travelText}, ùn nặng ${item.heavyText}. ${dEval?.rowLabel ?? ''}`}
                data-lead-min={item.leadMin}
                aria-checked={item.leadMin === selectedLead}
                className="compare-row-v2"
                onClick={(e) => {
                  onSelectLead(item.leadMin);
                  e.currentTarget.scrollIntoView({ block: 'nearest' });
                }}
              >
                <span className="compare-depart">
                  <span className="compare-clock tabular">
                    {item.departClock}
                    {item.departDayDelta > 0 && (
                      <span className="next-day-tag">+{item.departDayDelta}</span>
                    )}
                  </span>
                  <span className="compare-lead">{leadText}</span>
                </span>

                <span className="compare-arrive-col">
                  <span className="compare-cell-num compare-cell-arrive tabular">
                    {item.arriveClock}
                    {item.arriveDayDelta > 0 && (
                      <span className="next-day-tag">+{item.arriveDayDelta}</span>
                    )}
                  </span>
                  {dEval && (
                    <span className={`row-deadline-label row-deadline-label--${dEval.status}`}>
                      {dEval.rowLabel}
                    </span>
                  )}
                </span>

                <span className="compare-cell-num tabular">{item.travelText}</span>

                <span className="compare-cell-num compare-cell-heavy tabular">
                  {item.heavyText}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Expanded details (scrolled cleanly below the 3 rows on mobile; naturally visible on desktop) */}
      <div className="expanded-extras">
        {deadlineIso && (
          <DeadlineTimeline
            rows={analysis.rows}
            deadlineIso={deadlineIso}
            baseAsOfIso={committedAsOfIso}
            selectedLead={selectedLead}
            onSelectLead={onSelectLead}
          />
        )}

        <div className="secondary-badges-section">
          {selectedRow.badges.length > 0 && (
            <div className="compare-badges" aria-label="Nhận xét so sánh mốc đang chọn">
              {selectedRow.badges.map((badge) => (
                <span
                  key={badge.metric}
                  className={`metric-tag metric-tag--${badge.metric}`}
                >
                  {badge.label}
                </span>
              ))}
            </div>
          )}

          {analysis.allEqualNote && (
            <p className="advice-note">{analysis.allEqualNote}</p>
          )}

          {isFixtureMode && !activeScenarioId && (
            <p className="synthetic-warning-banner" role="note">
              {warningText}
            </p>
          )}

          {uiSource.disclaimer_text && !isFixtureMode && (
            <p className="advice-note" role="note">
              {uiSource.disclaimer_text}
            </p>
          )}

          <p className="advice-note">
            <Info size={13} aria-hidden="true" style={{ verticalAlign: 'middle', marginRight: 5 }} />
            {analysis.adviceNote}
          </p>
        </div>

        <details className="detail-disclosure">
          <summary>Chi tiết số giây &amp; hợp đồng DK7.2</summary>
          <dl className="provenance-grid tabular">
            <dt>Chế độ</dt>
            <dd>{appMode}</dd>
            {isFixtureMode && (
              <>
                <dt>Kịch bản</dt>
                <dd>{activeScenarioId ?? 'fixture-R0/R1'}</dd>
              </>
            )}
            <dt>Tên tuyến</dt>
            <dd>
              {activeRouteLabel} (mã {activeRouteId} · {analysis.lengthText})
            </dd>
            <dt>Schema</dt>
            <dd>{dk72.schema}</dd>
            <dt>Hồ sơ đặc trưng</dt>
            <dd>{dk72.feature_profile}</dd>
            <dt>Nguồn tuyến</dt>
            <dd>
              {uiSource.route_source_label} ({uiSource.route_source_kind})
            </dd>
            <dt>Backend dự báo</dt>
            <dd>
              {dk72.source} (
              {dk72.source === 'synthetic'
                ? 'mô hình synthetic'
                : 'ước tính minh họa, chưa phải AI đã huấn luyện'}
              )
            </dd>
            <dt>Mốc đang chọn (+{selectedRow.leadMin}p)</dt>
            <dd>
              Chạy {selectedRow.row.travel_s.toFixed(3)} s · Ùn nặng{' '}
              {selectedRow.row.heavy_s.toFixed(3)} s
              {selectedRow.leadMin > 0
                ? ` · Lệch chạy: ${formatSignedSecondsVi(travelDeltaRawS)}`
                : ''}
            </dd>
            {selectedRow.etaRangeText && (
              <>
                <dt>Khoảng ETA</dt>
                <dd>{selectedRow.etaRangeText}</dd>
              </>
            )}
          </dl>
        </details>
      </div>
    </div>
  );
}
