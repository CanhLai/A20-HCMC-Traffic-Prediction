import { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import type { SheetSnap } from '../domain/types';

interface BottomSheetProps {
  snap: SheetSnap;
  onSnapChange: (snap: SheetSnap) => void;
  collapsedHint: string;
  compactIdle?: boolean;
  hasResult?: boolean;
  modelMode?: boolean;
  children: ReactNode;
}

function getSnapHeightPx(
  snap: SheetSnap,
  viewportH: number,
  compactIdle = false,
  hasResult = false,
): number {
  const minCollapsed = 176;
  if (snap === 'collapsed') {
    return Math.min(Math.max(minCollapsed, Math.round(viewportH * 0.23)), 220);
  }
  if (snap === 'half') {
    if (compactIdle) {
      return Math.min(326, Math.round(viewportH * 0.42));
    }
    if (hasResult) {
      // Strictly guarantee >= 33.5% (> 1/3) interactive map gap between compact top bar (60px) and sheet top!
      const minGapPx = Math.ceil(viewportH * 0.338);
      return Math.max(360, viewportH - 60 - minGapPx);
    }
    // Custom A/B controls view before results
    const minGapPx = Math.ceil(viewportH * 0.345);
    return Math.max(290, viewportH - 170 - minGapPx);
  }
  return Math.round(viewportH * 0.86);
}

export function BottomSheet({
  snap,
  onSnapChange,
  collapsedHint,
  compactIdle = false,
  hasResult = false,
  modelMode = false,
  children,
}: BottomSheetProps) {
  const [viewportH, setViewportH] = useState<number>(() =>
    typeof window !== 'undefined' ? window.innerHeight : 844,
  );
  const [dragHeight, setDragHeight] = useState<number | null>(null);
  const dragRef = useRef<{
    pointerId: number;
    startY: number;
    startH: number;
    moved: boolean;
  } | null>(null);

  useEffect(() => {
    const update = () => setViewportH(window.innerHeight);
    window.addEventListener('resize', update);
    window.visualViewport?.addEventListener('resize', update);
    return () => {
      window.removeEventListener('resize', update);
      window.visualViewport?.removeEventListener('resize', update);
    };
  }, []);

  const currentHeightPx = dragHeight ?? getSnapHeightPx(snap, viewportH, compactIdle, hasResult);

  useEffect(() => {
    document.documentElement.style.setProperty('--sheet-visible-height', `${currentHeightPx}px`);
  }, [currentHeightPx]);

  const cycleSnap = () => {
    const next: SheetSnap =
      snap === 'collapsed' ? 'half' : snap === 'half' ? 'expanded' : 'half';
    onSnapChange(next);
  };

  const handlePointerDown = (e: React.PointerEvent<HTMLButtonElement>) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    dragRef.current = {
      pointerId: e.pointerId,
      startY: e.clientY,
      startH: getSnapHeightPx(snap, viewportH, compactIdle, hasResult),
      moved: false,
    };
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLButtonElement>) => {
    const drag = dragRef.current;
    if (!drag || drag.pointerId !== e.pointerId) return;
    const dy = drag.startY - e.clientY;
    if (Math.abs(dy) > 6) {
      drag.moved = true;
    }
    const minH = getSnapHeightPx('collapsed', viewportH, compactIdle, hasResult) - 20;
    const maxH = getSnapHeightPx('expanded', viewportH, compactIdle, hasResult) + 20;
    setDragHeight(Math.max(minH, Math.min(maxH, drag.startH + dy)));
  };

  const handlePointerUp = (e: React.PointerEvent<HTMLButtonElement>) => {
    const drag = dragRef.current;
    if (!drag || drag.pointerId !== e.pointerId) return;
    dragRef.current = null;

    if (!drag.moved) {
      setDragHeight(null);
      cycleSnap();
      return;
    }

    const finalH = dragHeight ?? drag.startH;
    const cH = getSnapHeightPx('collapsed', viewportH, compactIdle, hasResult);
    const hH = getSnapHeightPx('half', viewportH, compactIdle, hasResult);
    const eH = getSnapHeightPx('expanded', viewportH, compactIdle, hasResult);

    const candidates: [SheetSnap, number][] = [
      ['collapsed', Math.abs(finalH - cH)],
      ['half', Math.abs(finalH - hH)],
      ['expanded', Math.abs(finalH - eH)],
    ];
    candidates.sort((a, b) => a[1] - b[1]);
    setDragHeight(null);
    onSnapChange(candidates[0][0]);
  };

  return (
    <section
      className={`sheet-container ${dragHeight !== null ? 'sheet-container--dragging' : ''}`}
      style={{ height: `${currentHeightPx}px` }}
      aria-label="Bảng tùy chọn và kết quả so sánh"
      data-sheet-snap={snap}
      data-has-result={hasResult ? 'true' : 'false'}
    >
      <button
        type="button"
        className="sheet-handle-area"
        aria-label={
          snap === 'expanded'
            ? 'Thu gọn bảng xuống mức vừa'
            : snap === 'half'
              ? 'Mở rộng bảng để xem đầy đủ'
              : 'Mở bảng lên mức vừa'
        }
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        onPointerCancel={() => {
          dragRef.current = null;
          setDragHeight(null);
        }}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            cycleSnap();
          }
        }}
      >
        <span className="sheet-handle-bar" aria-hidden="true" />
        {(!modelMode || snap === 'collapsed') && <span className="sheet-handle-hint">{collapsedHint}</span>}
      </button>

      {modelMode && (
        <div className="model-scope" role="note">
          <strong>Ước tính từ mô hình AI huấn luyện trên dữ liệu mô phỏng.</strong>
          <span>Tuyến hình học giả định, không phải đường thật. Không sử dụng để dẫn đường.</span>
        </div>
      )}
      <div className="sheet-scroll">{children}</div>
    </section>
  );
}
