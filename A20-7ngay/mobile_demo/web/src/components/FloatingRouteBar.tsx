import { ArrowUpDown, MapPin, X } from 'lucide-react';
import type { PointTarget, SelectedPlace } from '../domain/types';
import { BrandMark } from './BrandMark';

interface FloatingRouteBarProps {
  sourceLabel: string;
  origin: SelectedPlace | null;
  destination: SelectedPlace | null;
  pickingTarget: PointTarget | null;
  onOpenSearch: (target: PointTarget) => void;
  onSwap: () => void;
  onCancelPicking: () => void;
}

export function FloatingRouteBar({
  sourceLabel,
  origin,
  destination,
  pickingTarget,
  onOpenSearch,
  onSwap,
  onCancelPicking,
}: FloatingRouteBarProps) {
  const canSwap = Boolean(origin || destination);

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
            disabled={!canSwap}
            aria-label="Đảo chiều điểm đi và điểm đến"
            title="Đảo chiều A và B"
          >
            <ArrowUpDown size={18} aria-hidden="true" />
          </button>
        </div>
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
