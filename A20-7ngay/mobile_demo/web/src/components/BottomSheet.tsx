import { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import type { SheetSnap } from '../domain/types';

interface BottomSheetProps {
  snap: SheetSnap;
  onSnapChange: (snap: SheetSnap) => void;
  collapsedHint: string;
  compactIdle?: boolean;
  children: ReactNode;
}

const SNAP_RATIO: Record<SheetSnap, number> = {
  collapsed: 0.25,
  half: 0.54,
  expanded: 0.84,
};

function getSnapHeightPx(snap: SheetSnap, viewportH: number, compactIdle = false): number {
  const minCollapsed = 184;
  if (snap === 'collapsed') {
    return Math.min(Math.max(minCollapsed, Math.round(viewportH * SNAP_RATIO.collapsed)), 230);
  }
  if (snap === 'half') {
    if (compactIdle) {
      return Math.min(316, Math.round(viewportH * 0.41));
    }
    // Always preserve at least 1/3 interactive map above the sheet on mobile
    return Math.min(Math.round(viewportH * SNAP_RATIO.half), Math.round(viewportH * 0.56));
  }
  return Math.round(viewportH * SNAP_RATIO.expanded);
}

export function BottomSheet({
  snap,
  onSnapChange,
  collapsedHint,
  compactIdle = false,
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

  const currentHeightPx = dragHeight ?? getSnapHeightPx(snap, viewportH, compactIdle);

  // Publish visible sheet height to CSS variable so attribution & map FAB never get covered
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
      startH: getSnapHeightPx(snap, viewportH, compactIdle),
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
    const minH = getSnapHeightPx('collapsed', viewportH, compactIdle) - 20;
    const maxH = getSnapHeightPx('expanded', viewportH, compactIdle) + 20;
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
    const cH = getSnapHeightPx('collapsed', viewportH, compactIdle);
    const hH = getSnapHeightPx('half', viewportH, compactIdle);
    const eH = getSnapHeightPx('expanded', viewportH, compactIdle);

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
        <span className="sheet-handle-hint">{collapsedHint}</span>
      </button>

      <div className="sheet-scroll">{children}</div>
    </section>
  );
}
