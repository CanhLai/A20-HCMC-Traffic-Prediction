import { useEffect, useRef } from 'react';
import { FlaskConical, X } from 'lucide-react';

interface ConfirmReplaceModalProps {
  isOpen: boolean;
  onCancel: () => void;
  onConfirm: () => void;
}

export function ConfirmReplaceModal({
  isOpen,
  onCancel,
  onConfirm,
}: ConfirmReplaceModalProps) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (isOpen) {
      if (!dialog.open) dialog.showModal();
    } else if (dialog.open) {
      dialog.close();
    }
  }, [isOpen]);

  const dialogProps = { closedby: 'any' } as Record<string, string>;

  return (
    <dialog
      ref={dialogRef}
      className="dk-dialog"
      aria-labelledby="confirm-replace-title"
      onCancel={(e) => {
        e.preventDefault();
        onCancel();
      }}
      onClick={(e) => {
        if (e.target === dialogRef.current) onCancel();
      }}
      {...dialogProps}
    >
      <div className="dialog-inner">
        <div className="dialog-header">
          <h2 id="confirm-replace-title" className="dialog-title">
            Thay bằng tuyến mẫu minh họa?
          </h2>
          <button
            type="button"
            className="icon-close-btn"
            onClick={onCancel}
            aria-label="Đóng hộp thoại xác nhận"
          >
            <X size={20} aria-hidden="true" />
          </button>
        </div>

        <div className="dialog-body">
          <p className="entry-desc">
            Tuyến mẫu sử dụng hai điểm cố định từ bộ dữ liệu kiểm thử hợp đồng DK7.2
            (không áp dụng cho điểm A/B bạn vừa chọn). Bạn có muốn thay hai điểm hiện tại bằng tuyến mẫu không?
          </p>

          <div className="confirm-actions">
            <button type="button" className="btn-secondary" onClick={onCancel}>
              Giữ điểm hiện tại
            </button>
            <button type="button" className="btn-primary" onClick={onConfirm}>
              <FlaskConical size={16} aria-hidden="true" />
              <span>Xác nhận mở tuyến mẫu</span>
            </button>
          </div>
        </div>
      </div>
    </dialog>
  );
}
