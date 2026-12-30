import { ArrowUpDown, FlaskConical, MapPin, Pencil, X } from 'lucide-react';
import type { PointTarget, SelectedPlace } from '../domain/types';
import { BrandMark } from './BrandMark';

interface FloatingRouteBarProps {
  sourceLabel: string;
  compactTitle?: string;
  origin: SelectedPlace | null;
  destination: SelectedPlace | null;
  pickingTarget: PointTarget | null;
  hasResult: boolean;
  isSampleMode: boolean;
  isProbeMode?: boolean;
  isEditingRoute: boolean;
  onToggleEditRoute: (editing: boolean) => void;
  onOpenSearch: (target: PointTarget) => void;
  onSwap: () => void;
  onCancelPicking: () => void;
}

export function FloatingRouteBar({
  sourceLabel,
  compactTitle = 'A → B',
  origin,
  destination,
  pickingTarget,
  hasResult,
  isSampleMode,
  isProbeMode = false,
  isEditingRoute,
  onToggleEditRoute,
  onOpenSearch,
  onSwap,
  onCancelPicking,
}: FloatingRouteBarProps) {
  const canSwapCustom = !isSampleMode && Boolean(origin || destination);

  // Compact single-line floating bar when displaying results on mobile/desktop (saves >100px vertical map space)
  if (hasResult && !isEditingRoute && !pickingTarget) {
    return (
      <header className="top-dock">
        <div className="route-bar-compact">
          <div className="compact-brand">
            <svg width="24" height="24" viewBox="0 0 28 28" fill="none" aria-hidden="true" style={{ flexShrink: 0 }}>
              <rect width="28" height="28" rx="8" fill="#0B6B5E" />
              <path
                d="M7 19C9.5 19 10.5 10.5 14 10.5C17.5 10.5 18.5 16.5 21 16.5"
                stroke="#FFFFFF"
                strokeWidth="2.4"
                strokeLinecap="round"
              />
              <circle cx="7" cy="19" r="2.2" fill="#8FE5C8" />
              <circle cx="21" cy="16.5" r="2.2" fill="#FFD166" />
            </svg>
            <div className="compact-text">
              <span className="compact-title">{compactTitle}</span>
            </div>
          </div>

          <span
            className={`source-pill source-pill--compact ${isProbeMode ? 'source-pill--probe' : ''}`}
            aria-label={`Nguồn dữ liệu: ${sourceLabel}`}
          >
            <FlaskConical size={12} aria-hidden="true" />
            <span>{sourceLabel}</span>
          </span>

          <button
            type="button"
            className="compact-edit-btn"
            onClick={() => onToggleEditRoute(true)}
            aria-label="Sửa điểm đi và điểm đến"
          >
            <Pencil size={14} aria-hidden="true" />
            <span>Sửa</span>
          </button>
        </div>
      </header>
    );
  }

  return (
    <header className="top-dock">
      <div className="route-card">
        <BrandMark sourceLabel={sourceLabel} />
        <div className="route-fields-row">
          <div className="route-fields-stack">
            <button
              type="button"
              className={`place-trigger ${pickingTarget === 'A' ? 'place-trigger--active' : ''}`}
              onClick={() => onOpenSearch('A')}
              aria-label="Chọn hoặc sửa điểm đi A"
            >
              <span className="point-dot" aria-hidden="true" />
              <span className="place-text">
                <span className={`place-value ${origin ? '' : 'place-value--placeholder'}`}>
                  {origin ? origin.label : 'Điểm đi'}
                </span>
              </span>
            </button>

            <button
              type="button"
              className={`place-trigger ${pickingTarget === 'B' ? 'place-trigger--active' : ''}`}
              onClick={() => onOpenSearch('B')}
              aria-label="Chọn hoặc sửa điểm đến B"
            >
              <MapPin className="point-pin" size={16} aria-hidden="true" />
              <span className="place-text">
                <span className={`place-value ${destination ? '' : 'place-value--placeholder'}`}>
                  {destination ? destination.label : 'Bạn muốn đến đâu?'}
                </span>
              </span>
            </button>
          </div>

          <button
            type="button"
            className="swap-btn"
            onClick={onSwap}
            disabled={!canSwapCustom}
            aria-label={
              isSampleMode
                ? 'Tuyến mẫu chỉ hỗ trợ một chiều'
                : 'Đảo chiều điểm đi và điểm đến'
            }
            title={
              isSampleMode
                ? 'Tuyến mẫu chỉ hỗ trợ một chiều từ A đến B'
                : 'Đảo chiều A và B'
            }
          >
            <ArrowUpDown size={18} aria-hidden="true" />
          </button>
        </div>

        {isSampleMode && (
          <p className="route-sample-hint">
            Tuyến mẫu chỉ hỗ trợ một chiều A → B. Sửa hoặc kéo ghim để chọn hành trình riêng.
          </p>
        )}

        {hasResult && isEditingRoute && (
          <div className="edit-close-row">
            <button
              type="button"
              className="link-btn"
              onClick={() => onToggleEditRoute(false)}
            >
              Thu gọn thanh sửa
            </button>
          </div>
        )}
      </div>

      {pickingTarget && (
        <div className="picking-banner" role="status" aria-live="polite">
          <span>
            Chạm lên bản đồ để đặt <strong>Điểm {pickingTarget}</strong>
          </span>
          <button
            type="button"
            className="picking-cancel-btn"
            onClick={onCancelPicking}
          >
            <X size={14} aria-hidden="true" style={{ verticalAlign: 'middle', marginRight: 4 }} />
            Hủy
          </button>
        </div>
      )}
    </header>
  );
}
