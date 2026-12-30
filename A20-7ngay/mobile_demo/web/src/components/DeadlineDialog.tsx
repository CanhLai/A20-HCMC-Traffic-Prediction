import { useEffect, useRef, useState } from 'react';
import { CalendarClock, Trash2, X } from 'lucide-react';
import {
  addMinutesToDeadline,
  buildDeadlineIso,
  computeDefaultDeadlineDate,
} from '../domain/deadline';
import { parseIsoInHcmc } from '../domain/hcmcTime';

interface DeadlineDialogProps {
  isOpen: boolean;
  baseAsOfIso: string;
  currentDeadlineIso: string | null;
  onClose: () => void;
  onApply: (deadlineIso: string) => void;
  onClear: () => void;
}

export function DeadlineDialog({
  isOpen,
  baseAsOfIso,
  currentDeadlineIso,
  onClose,
  onApply,
  onClear,
}: DeadlineDialogProps) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);
  const [dateIso, setDateIso] = useState<string>('');
  const [hhmm, setHhmm] = useState<string>('');
  // Tracks whether the user explicitly picked a date (or opened an existing saved deadline).
  // When true, editing the time input MUST preserve dateIso instead of resetting it to baseAsOfIso's date.
  const [hasCustomDate, setHasCustomDate] = useState(false);
  const [validationMsg, setValidationMsg] = useState<string | null>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    if (isOpen) {
      setValidationMsg(null);
      if (currentDeadlineIso) {
        const parts = parseIsoInHcmc(currentDeadlineIso);
        setDateIso(parts.isoDate);
        setHhmm(parts.hhmm);
        setHasCustomDate(true);
      } else {
        const preset = addMinutesToDeadline(baseAsOfIso, 25);
        setDateIso(preset.dateIso);
        setHhmm(preset.hhmm);
        setHasCustomDate(false);
      }
      if (!dialog.open) dialog.showModal();
    } else if (dialog.open) {
      dialog.close();
    }
  }, [isOpen, baseAsOfIso, currentDeadlineIso]);

  const baseParts = parseIsoInHcmc(baseAsOfIso);
  const plus25 = addMinutesToDeadline(baseAsOfIso, 25);
  const plus45 = addMinutesToDeadline(baseAsOfIso, 45);

  const rawPresets: { label: string; dateIso: string; hhmm: string }[] = [];
  if (baseParts.hhmm === '17:00') {
    rawPresets.push({
      label: '17:25 (mốc mẫu)',
      dateIso: baseParts.isoDate,
      hhmm: '17:25',
    });
  } else if (baseParts.hhmm === '23:50') {
    rawPresets.push({
      label: '00:15 (+1 ngày)',
      dateIso: computeDefaultDeadlineDate(baseAsOfIso, '00:15'),
      hhmm: '00:15',
    });
  }
  rawPresets.push(
    { label: `${plus25.hhmm} (+25p)`, dateIso: plus25.dateIso, hhmm: plus25.hhmm },
    { label: `${plus45.hhmm} (+45p)`, dateIso: plus45.dateIso, hhmm: plus45.hhmm },
  );

  // Deduplicate presets by exact timestamp so e.g. 17:25 or 00:15 never appears twice.
  const seenPresetKeys = new Set<string>();
  const presets = rawPresets.filter((p) => {
    const key = `${p.dateIso}T${p.hhmm}`;
    if (seenPresetKeys.has(key)) return false;
    seenPresetKeys.add(key);
    return true;
  });

  const handleApply = () => {
    try {
      const iso = buildDeadlineIso(dateIso, hhmm);
      onApply(iso);
      onClose();
    } catch (err) {
      setValidationMsg(err instanceof Error ? err.message : 'Ngày hoặc giờ hẹn không hợp lệ.');
    }
  };

  const dialogProps = { closedby: 'any' } as Record<string, string>;

  return (
    <dialog
      ref={dialogRef}
      className="dk-dialog"
      aria-labelledby="deadline-dialog-title"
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
          <h2 id="deadline-dialog-title" className="dialog-title">
            Đặt giờ hẹn đến nơi
          </h2>
          <button
            type="button"
            className="icon-close-btn"
            onClick={onClose}
            aria-label="Đóng hộp thoại giờ hẹn"
          >
            <X size={20} aria-hidden="true" />
          </button>
        </div>

        <div className="dialog-body">
          <p className="entry-desc">
            Xem ngay mỗi mốc xuất phát kịp hay trễ theo giờ TP.HCM (+07:00).
          </p>

          <div className="deadline-fields">
            <div className="deadline-field">
              <label htmlFor="deadline-date-input" className="time-input-label">
                Ngày hẹn
              </label>
              <input
                id="deadline-date-input"
                type="date"
                className="time-input"
                value={dateIso}
                onChange={(e) => {
                  setDateIso(e.target.value);
                  setHasCustomDate(true);
                  setValidationMsg(null);
                }}
              />
            </div>

            <div className="deadline-field">
              <label htmlFor="deadline-time-input" className="time-input-label">
                Giờ hẹn
              </label>
              <input
                id="deadline-time-input"
                type="time"
                className="time-input"
                value={hhmm}
                onChange={(e) => {
                  const next = e.target.value;
                  setHhmm(next);
                  // Only auto-suggest the date when the user has not chosen/saved one explicitly.
                  if (!hasCustomDate && next) {
                    setDateIso(computeDefaultDeadlineDate(baseAsOfIso, next));
                  }
                  setValidationMsg(null);
                }}
              />
            </div>
          </div>

          <div className="quick-times" aria-label="Chọn nhanh giờ hẹn">
            {presets.map((p) => (
              <button
                key={`${p.dateIso}T${p.hhmm}`}
                type="button"
                className={`quick-time-btn ${
                  dateIso === p.dateIso && hhmm === p.hhmm ? 'quick-time-btn--active' : ''
                }`}
                onClick={() => {
                  setDateIso(p.dateIso);
                  setHhmm(p.hhmm);
                  setHasCustomDate(false);
                  setValidationMsg(null);
                }}
              >
                {p.label}
              </button>
            ))}
          </div>

          {validationMsg && (
            <p className="error-detail" role="alert">
              {validationMsg}
            </p>
          )}

          <div className="confirm-actions">
            {currentDeadlineIso && (
              <button
                type="button"
                className="btn-ghost-danger"
                onClick={() => {
                  onClear();
                  onClose();
                }}
              >
                <Trash2 size={16} aria-hidden="true" />
                <span>Xóa giờ hẹn</span>
              </button>
            )}
            <button type="button" className="btn-primary" onClick={handleApply}>
              <CalendarClock size={17} aria-hidden="true" />
              <span>Áp dụng giờ hẹn</span>
            </button>
          </div>
        </div>
      </div>
    </dialog>
  );
}
