import { useEffect, useMemo, useRef, useState } from 'react';
import { Crosshair, MapPin, Search, Trash2, X } from 'lucide-react';
import { searchLandmarks } from '../data/hcmcLandmarks';
import type { HcmcLandmark, PointTarget, SelectedPlace } from '../domain/types';

interface PlaceSearchDialogProps {
  isOpen: boolean;
  target: PointTarget;
  currentPlace: SelectedPlace | null;
  hasAnyPlace: boolean;
  onClose: () => void;
  onSelectLandmark: (target: PointTarget, landmark: HcmcLandmark) => void;
  onPickOnMap: (target: PointTarget) => void;
  onClearOne: (target: PointTarget) => void;
  onClearBoth: () => void;
}

export function PlaceSearchDialog({
  isOpen,
  target,
  currentPlace,
  hasAnyPlace,
  onClose,
  onSelectLandmark,
  onPickOnMap,
  onClearOne,
  onClearBoth,
}: PlaceSearchDialogProps) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [query, setQuery] = useState('');

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    if (isOpen) {
      setQuery('');
      if (!dialog.open) {
        dialog.showModal();
      }
      window.setTimeout(() => inputRef.current?.focus(), 40);
    } else if (dialog.open) {
      dialog.close();
    }
  }, [isOpen]);

  const matches = useMemo(() => searchLandmarks(query), [query]);

  const handleClose = () => {
    onClose();
  };

  const handleSearchKeyDown = (event: React.KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'Enter') {
      event.preventDefault();
      // IME-safe check (covers Vietnamese Telex/VNI + Safari WebKit bug 165004 via keyCode 229)
      if (event.nativeEvent.isComposing || event.keyCode === 229) {
        return;
      }
      if (matches.length > 0) {
        onSelectLandmark(target, matches[0]);
      }
    }
  };

  const dialogProps = { closedby: 'any' } as Record<string, string>;

  return (
    <dialog
      ref={dialogRef}
      className="dk-dialog"
      aria-labelledby="search-dialog-title"
      onCancel={(e) => {
        e.preventDefault();
        handleClose();
      }}
      onClick={(e) => {
        // Fallback light dismiss for browsers without closedby="any" (e.g. Safari)
        if (e.target === dialogRef.current) {
          handleClose();
        }
      }}
      {...dialogProps}
    >
      <div className="dialog-inner">
        <div className="dialog-header">
          <h2 id="search-dialog-title" className="dialog-title">
            {target === 'A' ? 'Chọn điểm đi (A)' : 'Chọn điểm đến (B)'}
          </h2>
          <button
            type="button"
            className="icon-close-btn"
            onClick={handleClose}
            aria-label="Đóng hộp thoại tìm kiếm"
          >
            <X size={20} aria-hidden="true" />
          </button>
        </div>

        <div className="dialog-body">
          <form
            className="search-form"
            onSubmit={(e) => {
              e.preventDefault();
              if (matches.length > 0) {
                onSelectLandmark(target, matches[0]);
              }
            }}
          >
            <label htmlFor="place-search-input" className="sr-only">
              Tìm địa điểm mẫu tại TP.HCM
            </label>
            <div className="search-input-wrap">
              <Search className="search-icon" size={18} aria-hidden="true" />
              <input
                ref={inputRef}
                id="place-search-input"
                type="search"
                className="search-input"
                placeholder="Gõ không dấu, vd: ben thanh, hang xanh..."
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={handleSearchKeyDown}
                autoComplete="off"
              />
            </div>
            <p className="search-scope">
              8 địa điểm công cộng mẫu tại TP.HCM · Tìm cục bộ trên máy, hỗ trợ bỏ dấu và đ/Đ.
            </p>
          </form>

          {matches.length > 0 ? (
            <ul className="landmark-list" aria-label="Danh sách địa điểm phù hợp">
              {matches.map((place) => (
                <li key={place.id}>
                  <button
                    type="button"
                    className="landmark-btn"
                    onClick={() => onSelectLandmark(target, place)}
                  >
                    <MapPin
                      size={18}
                      aria-hidden="true"
                      style={{ color: target === 'A' ? '#0F8A5F' : '#D13426', flexShrink: 0 }}
                    />
                    <span>
                      <span className="landmark-name" style={{ display: 'block' }}>
                        {place.name}
                      </span>
                      <span className="landmark-district" style={{ display: 'block' }}>
                        {place.district}
                      </span>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="entry-desc">
              Không tìm thấy địa điểm khớp &ldquo;{query}&rdquo;. Bạn có thể chạm trực tiếp trên bản đồ để ghim.
            </p>
          )}

          <div className="dialog-tools">
            <button
              type="button"
              className="btn-secondary"
              onClick={() => onPickOnMap(target)}
            >
              <Crosshair size={18} aria-hidden="true" />
              <span>Chọn điểm {target} trên bản đồ</span>
            </button>

            {(currentPlace || hasAnyPlace) && (
              <div className="dialog-tools-row">
                {currentPlace && (
                  <button
                    type="button"
                    className="btn-ghost-danger"
                    onClick={() => onClearOne(target)}
                  >
                    <Trash2 size={16} aria-hidden="true" />
                    <span>Xóa điểm {target}</span>
                  </button>
                )}
                {hasAnyPlace && (
                  <button
                    type="button"
                    className="btn-ghost-danger"
                    onClick={onClearBoth}
                  >
                    <Trash2 size={16} aria-hidden="true" />
                    <span>Xóa cả hai điểm</span>
                  </button>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </dialog>
  );
}
