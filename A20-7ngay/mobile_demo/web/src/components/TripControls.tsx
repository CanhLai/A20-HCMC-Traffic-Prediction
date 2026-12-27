import { Bike, Car, Clock, Play } from 'lucide-react';
import {
  buildHcmcIso,
  getNowHcmcParts,
  isTimePastTodayHcmc,
  previewThreeDepartures,
} from '../domain/hcmcTime';
import type { TimeMode, VehicleMode } from '../domain/types';

const QUICK_TIMES = ['07:30', '17:00', '23:50'] as const;

interface TripControlsProps {
  mode: VehicleMode;
  timeMode: TimeMode;
  customHhmm: string;
  customDayOffset: 0 | 1;
  canSubmit: boolean;
  isLoading: boolean;
  submitLabel?: string;
  onModeChange: (mode: VehicleMode) => void;
  onTimeModeChange: (timeMode: TimeMode) => void;
  onCustomTimeChange: (hhmm: string, dayOffset: 0 | 1) => void;
  onSubmit: () => void;
  onCancelLoading: () => void;
}

export function TripControls({
  mode,
  timeMode,
  customHhmm,
  customDayOffset,
  canSubmit,
  isLoading,
  submitLabel = 'So sánh giờ đi',
  onModeChange,
  onTimeModeChange,
  onCustomTimeChange,
  onSubmit,
  onCancelLoading,
}: TripControlsProps) {
  const nowParts = getNowHcmcParts();
  const isPastToday = isTimePastTodayHcmc(customHhmm, nowParts);
  const effectiveAsOf =
    timeMode === 'now'
      ? nowParts.isoWithOffset
      : buildHcmcIso(customHhmm, customDayOffset, nowParts);
  const previewSlots = previewThreeDepartures(effectiveAsOf);

  return (
    <div className="controls-stack">
      <div className="segmented-row">
        <div className="segmented" role="radiogroup" aria-label="Chọn phương tiện">
          <button
            type="button"
            role="radio"
            aria-checked={mode === 'motorcycle'}
            className="segmented-option"
            onClick={() => onModeChange('motorcycle')}
          >
            <Bike size={16} aria-hidden="true" />
            <span>Xe máy</span>
          </button>
          <button
            type="button"
            role="radio"
            aria-checked={mode === 'passenger'}
            className="segmented-option"
            onClick={() => onModeChange('passenger')}
          >
            <Car size={16} aria-hidden="true" />
            <span>Ô tô</span>
          </button>
        </div>

        <div className="segmented" role="radiogroup" aria-label="Chọn mốc giờ xuất phát">
          <button
            type="button"
            role="radio"
            aria-checked={timeMode === 'now'}
            className="segmented-option"
            onClick={() => onTimeModeChange('now')}
          >
            <Play size={14} aria-hidden="true" />
            <span>Đi ngay</span>
          </button>
          <button
            type="button"
            role="radio"
            aria-checked={timeMode === 'custom'}
            className="segmented-option"
            onClick={() => onTimeModeChange('custom')}
          >
            <Clock size={14} aria-hidden="true" />
            <span>Chọn giờ</span>
          </button>
        </div>
      </div>

      {timeMode === 'custom' && (
        <div className="time-picker-panel">
          <div className="time-input-row">
            <label htmlFor="custom-time-input" className="time-input-label">
              Giờ xuất phát (TP.HCM)
            </label>
            <input
              id="custom-time-input"
              type="time"
              className="time-input"
              value={customHhmm}
              onChange={(e) => {
                const nextHhmm = e.target.value;
                if (!nextHhmm) return;
                const autoOffset: 0 | 1 = isTimePastTodayHcmc(nextHhmm, nowParts) ? 1 : 0;
                onCustomTimeChange(nextHhmm, autoOffset);
              }}
            />
          </div>

          <div className="quick-times" aria-label="Chọn nhanh khung giờ">
            {QUICK_TIMES.map((preset) => (
              <button
                key={preset}
                type="button"
                className={`quick-time-btn ${customHhmm === preset ? 'quick-time-btn--active' : ''}`}
                onClick={() => {
                  const autoOffset: 0 | 1 = isTimePastTodayHcmc(preset, nowParts) ? 1 : 0;
                  onCustomTimeChange(preset, autoOffset);
                }}
              >
                {preset}
              </button>
            ))}
          </div>

          {isPastToday && (
            <div className="past-time-notice">
              <span>
                {customDayOffset === 1
                  ? 'Giờ này đã qua hôm nay · Đang tính cho ngày mai'
                  : 'Giờ này đã qua hôm nay · Đang tính mốc hôm nay'}
              </span>
              <button
                type="button"
                className="link-btn"
                onClick={() =>
                  onCustomTimeChange(customHhmm, customDayOffset === 1 ? 0 : 1)
                }
              >
                {customDayOffset === 1 ? 'Đổi về hôm nay' : 'Đổi sang ngày mai'}
              </button>
            </div>
          )}
        </div>
      )}

      <div className="slot-preview tabular">
        <span>3 mốc so sánh ({timeMode === 'now' ? 'theo giờ TP.HCM' : customDayOffset === 1 ? 'ngày mai' : 'hôm nay'}):</span>
        <strong>
          {previewSlots
            .map((slot) => `${slot.hhmm}${slot.dayDelta > 0 ? ' (+1)' : ''}`)
            .join(' · ')}
        </strong>
      </div>

      <div className="cta-row">
        <button
          type="button"
          className="btn-primary"
          disabled={!canSubmit || isLoading}
          aria-busy={isLoading}
          onClick={onSubmit}
        >
          {isLoading ? (
            <>
              <span className="spinner" aria-hidden="true" />
              <span>Đang so sánh 3 mốc giờ...</span>
            </>
          ) : (
            <span>{submitLabel}</span>
          )}
        </button>

        {isLoading && (
          <button
            type="button"
            className="cta-cancel"
            onClick={onCancelLoading}
          >
            Hủy
          </button>
        )}
      </div>
    </div>
  );
}
