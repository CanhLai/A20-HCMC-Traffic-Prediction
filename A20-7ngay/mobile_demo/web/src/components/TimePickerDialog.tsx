import { useEffect, useRef, useState } from 'react';
import { Clock, Play, X } from 'lucide-react';
import { getNowHcmcParts, isTimePastTodayHcmc } from '../domain/hcmcTime';
import type { TimeMode } from '../domain/types';

const QUICK_TIMES = ['07:30', '17:00', '23:50'] as const;

interface TimePickerDialogProps {
  isOpen: boolean;
  timeMode: TimeMode;
  customHhmm: string;
  customDayOffset: 0 | 1;
  onClose: () => void;
  onSelectNow: () => void;
  onSelectCustom: (hhmm: string, dayOffset: 0 | 1) => void;
}

export function TimePickerDialog({
  isOpen,
  timeMode,
  customHhmm,
  customDayOffset,
  onClose,
  onSelectNow,
  onSelectCustom,
}: TimePickerDialogProps) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);

  // Manual entry is a draft. Escape must not silently change the trip.
  const [draft, setDraft] = useState({ hhmm: customHhmm, offset: customDayOffset, mode: timeMode });

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (isOpen) {
      if (!dialog.open) {
        setDraft({ hhmm: customHhmm, offset: customDayOffset, mode: timeMode });
        dialog.showModal();
      }
    } else if (dialog.open) {
      dialog.close();
    }
  }, [isOpen, customHhmm, customDayOffset, timeMode]);

  const nowParts = getNowHcmcParts();
  const isPastToday = isTimePastTodayHcmc(draft.hhmm, nowParts);
  const dialogProps = { closedby: 'any' } as Record<string, string>;

  return (
    <dialog
      ref={dialogRef}
      className="dk-dialog"
      aria-labelledby="time-dialog-title"
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      onClick={(e) => {
        if (e.target === dialogRef.current) onClose();
      }}
      {...dialogProps}
    >
      <div className="dialog-inner">
        <div className="dialog-header">
          <h2 id="time-dialog-title" className="dialog-title">
            Chọn mốc giờ xuất phát
          </h2>
          <button
            type="button"
            className="icon-close-btn"
            onClick={onClose}
            aria-label="Đóng hộp thoại chọn giờ"
          >
            <X size={20} aria-hidden="true" />
          </button>
        </div>

        <div className="dialog-body">
          <div className="segmented" role="radiogroup" aria-label="Chế độ giờ xuất phát">
            <button
              type="button"
              role="radio"
              aria-checked={draft.mode === 'now'}
              className="segmented-option"
              onClick={() => {
                onSelectNow();
                onClose();
              }}
            >
              <Play size={14} aria-hidden="true" />
              <span>Đi ngay ({nowParts.hhmm})</span>
            </button>
            <button
              type="button"
              role="radio"
              aria-checked={draft.mode === 'custom'}
              className="segmented-option"
              onClick={() => {
                setDraft({ ...draft, mode: 'custom' });
              }}
            >
              <Clock size={14} aria-hidden="true" />
              <span>Chọn giờ</span>
            </button>
          </div>

          <div className="time-input-row">
            <label htmlFor="dialog-time-input" className="time-input-label">
              Giờ gốc (TP.HCM)
            </label>
            <input
              id="dialog-time-input"
              type="time"
              className="time-input"
              value={draft.hhmm}
              onChange={(e) => {
                const next = e.target.value;
                const autoOffset: 0 | 1 = isTimePastTodayHcmc(next, nowParts) ? 1 : 0;
                setDraft({ hhmm: next, offset: autoOffset, mode: 'custom' });
              }}
            />
          </div>

          <div className="quick-times" aria-label="Chọn nhanh khung giờ">
            {QUICK_TIMES.map((preset) => (
              <button
                key={preset}
                type="button"
                className={`quick-time-btn ${
                  draft.mode === 'custom' && draft.hhmm === preset ? 'quick-time-btn--active' : ''
                }`}
                onClick={() => {
                  const autoOffset: 0 | 1 = isTimePastTodayHcmc(preset, nowParts) ? 1 : 0;
                  onSelectCustom(preset, autoOffset);
                  onClose();
                }}
              >
                {preset}
              </button>
            ))}
          </div>

          {draft.mode === 'custom' && isPastToday && (
            <div className="past-time-notice">
              <span>
                {draft.offset === 1
                  ? 'Giờ này đã qua hôm nay · Đang tính cho ngày mai'
                  : 'Giờ này đã qua hôm nay · Đang tính mốc hôm nay'}
              </span>
              <button
                type="button"
                className="link-btn"
                onClick={() => setDraft({ ...draft, offset: draft.offset === 1 ? 0 : 1 })}
              >
                {draft.offset === 1 ? 'Đổi về hôm nay' : 'Đổi sang ngày mai'}
              </button>
            </div>
          )}

          <button
            type="button"
            className="btn-primary"
            disabled={draft.mode === 'custom' && !draft.hhmm}
            onClick={() => {
              if (draft.mode === 'custom') onSelectCustom(draft.hhmm, draft.offset);
              onClose();
            }}
          >
            Xong
          </button>
        </div>
      </div>
    </dialog>
  );
}
