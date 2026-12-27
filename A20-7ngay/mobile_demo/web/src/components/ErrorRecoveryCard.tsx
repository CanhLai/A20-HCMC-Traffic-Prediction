import { AlertTriangle, FlaskConical, RefreshCw } from 'lucide-react';
import type { UiErrorState } from '../domain/types';

interface ErrorRecoveryCardProps {
  error: UiErrorState;
  onRetry: () => void;
  onOpenSample: () => void;
  onEditPoints: () => void;
}

export function ErrorRecoveryCard({
  error,
  onRetry,
  onOpenSample,
  onEditPoints,
}: ErrorRecoveryCardProps) {
  return (
    <div className="error-card" role="alert">
      <div className="error-head">
        <AlertTriangle size={20} aria-hidden="true" style={{ flexShrink: 0, marginTop: 2 }} />
        <div>
          <h3 className="error-title">{error.title}</h3>
          <p className="error-detail">{error.detail}</p>
        </div>
      </div>

      <div className="error-actions">
        {error.canRetry && (
          <button type="button" className="btn-secondary" onClick={onRetry}>
            <RefreshCw size={16} aria-hidden="true" />
            <span>Thử lại</span>
          </button>
        )}

        {error.canUseSample && (
          <button type="button" className="btn-primary" onClick={onOpenSample}>
            <FlaskConical size={16} aria-hidden="true" />
            <span>Mở tuyến mẫu</span>
          </button>
        )}

        {error.canEditPoints && (
          <button type="button" className="btn-secondary" onClick={onEditPoints}>
            <span>Sửa điểm A/B</span>
          </button>
        )}
      </div>
    </div>
  );
}
