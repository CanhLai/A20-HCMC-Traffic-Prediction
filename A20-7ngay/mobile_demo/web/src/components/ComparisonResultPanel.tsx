import { FlaskConical, Info } from 'lucide-react';
import type {
  DisplayRoute,
  DK72Response,
  RouteComparisonAnalysis,
  UiSourceInfo,
  VehicleMode,
} from '../domain/types';
import { formatDistanceKmVi } from '../domain/comparison';

interface ComparisonResultPanelProps {
  uiSource: UiSourceInfo;
  dk72: DK72Response;
  routes: DisplayRoute[];
  routeLengthsM: Record<string, number>;
  activeRouteId: string;
  selectedLead: 0 | 15 | 30;
  analysis: RouteComparisonAnalysis;
  timeMode: 'now' | 'custom';
  mode: VehicleMode;
  onSelectRoute: (routeId: string) => void;
  onSelectLead: (lead: 0 | 15 | 30) => void;
}

export function ComparisonResultPanel({
  uiSource,
  dk72,
  routes,
  routeLengthsM,
  activeRouteId,
  selectedLead,
  analysis,
  timeMode,
  mode,
  onSelectRoute,
  onSelectLead,
}: ComparisonResultPanelProps) {
  const selectedRow =
    analysis.rows.find((item) => item.leadMin === selectedLead) ?? analysis.rows[0];

  const vehicleLabel = mode === 'motorcycle' ? 'Xe máy' : 'Ô tô';

  return (
    <div className="results-stack">
      <div className="source-banner" role="status">
        <FlaskConical size={16} aria-hidden="true" style={{ flexShrink: 0 }} />
        <span>{uiSource.badge_text}</span>
      </div>

      {routes.length > 1 && (
        <div className="route-switcher" role="radiogroup" aria-label="Chọn tuyến đường mẫu">
          {routes.map((route) => {
            const len = routeLengthsM[route.route_id];
            return (
              <button
                key={route.route_id}
                type="button"
                role="radio"
                aria-checked={route.route_id === activeRouteId}
                className="route-tab"
                onClick={() => onSelectRoute(route.route_id)}
              >
                Tuyến {route.route_id}
                {len ? ` · ${formatDistanceKmVi(len)}` : ''}
              </button>
            );
          })}
        </div>
      )}

      <div className="result-summary">
        <div className="summary-main">
          <div className="summary-eta tabular">{selectedRow.travelText}</div>
          <div className="summary-arrive tabular">
            Đến {selectedRow.arriveClock}
            {selectedRow.arriveDayDelta > 0 && (
              <span className="next-day-tag">+{selectedRow.arriveDayDelta} ngày</span>
            )}
          </div>
        </div>
        <div className="summary-meta tabular">
          <span>Tuyến {analysis.routeId}</span>
          <span>· {analysis.lengthText}</span>
          <span>· {vehicleLabel}</span>
          <span>· Ùn nặng {selectedRow.heavyText}</span>
          {selectedRow.etaRangeText && <span>· Khoảng: {selectedRow.etaRangeText}</span>}
        </div>
        {selectedRow.deltaSummary && (
          <p className="summary-delta">{selectedRow.deltaSummary}</p>
        )}
      </div>

      <div>
        <div className="compare-header" aria-hidden="true">
          <span>Xuất phát</span>
          <span>Đi đường</span>
          <span>Đến nơi</span>
          <span>Ùn nặng</span>
        </div>

        <div className="compare-list" role="radiogroup" aria-label="So sánh 3 mốc giờ xuất phát">
          {analysis.rows.map((item) => {
            const leadText =
              item.leadMin === 0
                ? timeMode === 'now'
                  ? 'Đi ngay'
                  : 'Mốc gốc'
                : `+${item.leadMin} phút`;

            return (
              <button
                key={item.leadMin}
                type="button"
                role="radio"
                aria-checked={item.leadMin === selectedLead}
                className="compare-row"
                onClick={() => onSelectLead(item.leadMin)}
              >
                <div className="compare-row-grid">
                  <span className="compare-depart">
                    <span className="compare-clock tabular">
                      {item.departClock}
                      {item.departDayDelta > 0 && (
                        <span className="next-day-tag">+{item.departDayDelta} ngày</span>
                      )}
                    </span>
                    <span className="compare-lead">{leadText}</span>
                  </span>

                  <span className="compare-cell-num tabular">{item.travelText}</span>

                  <span className="compare-cell-num tabular">
                    {item.arriveClock}
                    {item.arriveDayDelta > 0 && (
                      <span className="next-day-tag">+{item.arriveDayDelta} ngày</span>
                    )}
                  </span>

                  <span className="compare-cell-num compare-cell-heavy tabular">
                    {item.heavyText}
                  </span>
                </div>

                {item.badges.length > 0 && (
                  <div className="compare-badges">
                    {item.badges.map((badge) => (
                      <span
                        key={badge.metric}
                        className={`metric-tag metric-tag--${badge.metric}`}
                      >
                        {badge.label}
                      </span>
                    ))}
                  </div>
                )}
              </button>
            );
          })}
        </div>
      </div>

      {analysis.allEqualNote && (
        <p className="advice-note">{analysis.allEqualNote}</p>
      )}

      <p className="advice-note">
        <Info size={14} aria-hidden="true" style={{ verticalAlign: 'middle', marginRight: 5 }} />
        {analysis.adviceNote}
      </p>

      <details className="detail-disclosure">
        <summary>Chi tiết nguồn dữ liệu và hợp đồng DK7.2</summary>
        <dl className="provenance-grid tabular">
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
            {dk72.source} (thời gian minh họa, không phải AI thật)
          </dd>
          <dt>Giây thô (mốc chọn)</dt>
          <dd>
            Đi {selectedRow.row.travel_s.toFixed(3)} s · Ùn nặng{' '}
            {selectedRow.row.heavy_s.toFixed(3)} s
          </dd>
        </dl>
      </details>
    </div>
  );
}
