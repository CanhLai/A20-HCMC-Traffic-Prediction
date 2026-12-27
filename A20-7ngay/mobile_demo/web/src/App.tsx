import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Crosshair, FlaskConical } from 'lucide-react';
import { BottomSheet } from './components/BottomSheet';
import { ComparisonResultPanel } from './components/ComparisonResultPanel';
import { ConfirmReplaceModal } from './components/ConfirmReplaceModal';
import { ErrorRecoveryCard } from './components/ErrorRecoveryCard';
import { FloatingRouteBar } from './components/FloatingRouteBar';
import { MapCanvas } from './components/MapCanvas';
import { PlaceSearchDialog } from './components/PlaceSearchDialog';
import { TripControls } from './components/TripControls';
import {
  analyzeRouteComparison,
  validateDk72Response,
  type ValidatedCompareData,
} from './domain/comparison';
import { arePointsTooClose } from './domain/geo';
import { buildHcmcIso, getNowHcmcParts, isTimePastTodayHcmc } from './domain/hcmcTime';
import type {
  CapabilitiesResponse,
  DisplayRoute,
  HcmcLandmark,
  InputMode,
  LatLon,
  PointTarget,
  SelectedPlace,
  SheetSnap,
  TimeMode,
  UiErrorState,
  UiSourceInfo,
  VehicleMode,
} from './domain/types';
import { ApiRequestError, fetchCapabilities, requestCompare } from './services/compareApi';

const DEFAULT_CUSTOM_TIME = '17:00';

export default function App() {
  const [capabilities, setCapabilities] = useState<CapabilitiesResponse | null>(null);
  const [inputMode, setInputMode] = useState<InputMode>('idle');
  const [origin, setOrigin] = useState<SelectedPlace | null>(null);
  const [destination, setDestination] = useState<SelectedPlace | null>(null);

  const [mode, setMode] = useState<VehicleMode>('motorcycle');
  const [timeMode, setTimeMode] = useState<TimeMode>('now');
  const [customHhmm, setCustomHhmm] = useState<string>(DEFAULT_CUSTOM_TIME);
  const [customDayOffset, setCustomDayOffset] = useState<0 | 1>(() =>
    isTimePastTodayHcmc(DEFAULT_CUSTOM_TIME, getNowHcmcParts()) ? 1 : 0,
  );

  const [sheetSnap, setSheetSnap] = useState<SheetSnap>('half');
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchTarget, setSearchTarget] = useState<PointTarget>('A');
  const [pickingTarget, setPickingTarget] = useState<PointTarget | null>(null);
  const [confirmSampleOpen, setConfirmSampleOpen] = useState(false);

  const [isLoading, setIsLoading] = useState(false);
  const [errorState, setErrorState] = useState<UiErrorState | null>(null);

  const [uiSource, setUiSource] = useState<UiSourceInfo | null>(null);
  const [validatedData, setValidatedData] = useState<ValidatedCompareData | null>(null);
  const [lastAsOfIso, setLastAsOfIso] = useState<string | null>(null);
  const [activeRouteId, setActiveRouteId] = useState<string | null>(null);
  const [selectedLead, setSelectedLead] = useState<0 | 15 | 30>(0);
  const [fitSignal, setFitSignal] = useState(0);
  const [toastMsg, setToastMsg] = useState<string | null>(null);

  const requestCounterRef = useRef(0);
  const abortControllerRef = useRef<AbortController | null>(null);
  const toastTimerRef = useRef<number | null>(null);
  const lastAttemptTypeRef = useRef<'sample' | 'custom'>('sample');

  const showNotice = useCallback((msg: string) => {
    setToastMsg(msg);
    if (toastTimerRef.current !== null) {
      window.clearTimeout(toastTimerRef.current);
    }
    toastTimerRef.current = window.setTimeout(() => setToastMsg(null), 3200);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    fetchCapabilities(controller.signal)
      .then((caps) => setCapabilities(caps))
      .catch(() => {
        // Keep safe defaults if server momentarily unreachable on boot.
      });
    return () => {
      controller.abort();
      abortControllerRef.current?.abort();
      if (toastTimerRef.current !== null) {
        window.clearTimeout(toastTimerRef.current);
      }
    };
  }, []);

  const cancelInFlight = useCallback(() => {
    requestCounterRef.current += 1;
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    setIsLoading(false);
  }, []);

  const clearResults = useCallback(() => {
    setValidatedData(null);
    setUiSource(null);
    setLastAsOfIso(null);
    setActiveRouteId(null);
    setSelectedLead(0);
    setErrorState(null);
  }, []);

  const computeEffectiveAsOf = useCallback(
    (targetTimeMode: TimeMode, hhmm: string, dayOffset: 0 | 1): string => {
      const nowParts = getNowHcmcParts();
      return targetTimeMode === 'now'
        ? nowParts.isoWithOffset
        : buildHcmcIso(hhmm, dayOffset, nowParts);
    },
    [],
  );

  const executeCompare = useCallback(
    async (opts: {
      nextInputType: 'sample' | 'custom';
      nextMode: VehicleMode;
      nextTimeMode: TimeMode;
      nextHhmm: string;
      nextDayOffset: 0 | 1;
      nextOrigin?: SelectedPlace | null;
      nextDestination?: SelectedPlace | null;
      shouldFitMap?: boolean;
    }) => {
      cancelInFlight();
      lastAttemptTypeRef.current = opts.nextInputType;
      const currentReqId = requestCounterRef.current;
      const controller = new AbortController();
      abortControllerRef.current = controller;

      const asOfIso = computeEffectiveAsOf(
        opts.nextTimeMode,
        opts.nextHhmm,
        opts.nextDayOffset,
      );

      setIsLoading(true);
      setErrorState(null);

      try {
        const resp = await requestCompare(
          opts.nextInputType === 'sample'
            ? {
                input_type: 'sample',
                mode: opts.nextMode,
                as_of: asOfIso,
              }
            : {
                input_type: 'custom',
                mode: opts.nextMode,
                as_of: asOfIso,
                origin: opts.nextOrigin?.coords,
                destination: opts.nextDestination?.coords,
              },
          controller.signal,
        );

        // Ignore stale out-of-order responses
        if (currentReqId !== requestCounterRef.current) {
          return;
        }

        const validated = validateDk72Response(
          resp.dk72_response,
          resp.display_routes,
          opts.nextMode,
        );

        const firstRoute: DisplayRoute = validated.routes[0];
        setInputMode('sample');
        setUiSource(resp.ui_source);
        setValidatedData(validated);
        setLastAsOfIso(asOfIso);
        setActiveRouteId((prev) =>
          prev && validated.byRouteLead.has(prev) ? prev : firstRoute.route_id,
        );
        setSelectedLead(0);

        if (opts.nextInputType === 'sample') {
          setOrigin({
            label: 'Điểm đầu tuyến mẫu (A)',
            coords: firstRoute.origin,
            kind: 'sample',
          });
          setDestination({
            label: 'Điểm cuối tuyến mẫu (B)',
            coords: firstRoute.destination,
            kind: 'sample',
          });
        }

        setPickingTarget(null);
        setSheetSnap((prev) => (prev === 'collapsed' ? 'half' : prev));
        if (opts.shouldFitMap !== false) {
          setFitSignal((s) => s + 1);
        }
      } catch (err) {
        if (currentReqId !== requestCounterRef.current) {
          return;
        }
        if (err instanceof DOMException && err.name === 'AbortError') {
          return;
        }
        // Clear stale results on error, preserve user's A/B and vehicle
        setValidatedData(null);
        setUiSource(null);
        setLastAsOfIso(null);
        setActiveRouteId(null);

        if (err instanceof ApiRequestError) {
          setErrorState(err.uiError);
        } else {
          setErrorState({
            code: 'DK72_INVALID_RESULT',
            title: 'Dữ liệu dự báo không hợp lệ',
            detail:
              err instanceof Error
                ? err.message
                : 'Kết quả trả về không đạt kiểm tra hợp đồng DK7.2.',
            canUseSample: true,
            canRetry: true,
            canEditPoints: true,
          });
        }
        setSheetSnap('half');
      } finally {
        if (currentReqId === requestCounterRef.current) {
          setIsLoading(false);
          abortControllerRef.current = null;
        }
      }
    },
    [cancelInFlight, computeEffectiveAsOf],
  );

  // Escape key closes top-most layer first
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return;
      if (confirmSampleOpen) {
        setConfirmSampleOpen(false);
      } else if (searchOpen) {
        setSearchOpen(false);
      } else if (pickingTarget) {
        setPickingTarget(null);
      } else if (sheetSnap === 'expanded') {
        setSheetSnap('half');
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [confirmSampleOpen, searchOpen, pickingTarget, sheetSnap]);

  const exitSampleAndClear = useCallback(() => {
    cancelInFlight();
    clearResults();
    setInputMode('custom');
  }, [cancelInFlight, clearResults]);

  const applyPoint = useCallback(
    (target: PointTarget, place: SelectedPlace, autoAdvance: boolean) => {
      const other = target === 'A' ? destination : origin;
      if (other && arePointsTooClose(place.coords, other.coords)) {
        setErrorState({
          code: 'INVALID_REQUEST',
          title: 'Điểm A và điểm B đang trùng nhau',
          detail: 'Vui lòng chọn hai điểm cách nhau ít nhất 30 mét.',
          canUseSample: true,
          canRetry: false,
          canEditPoints: true,
        });
        return;
      }

      exitSampleAndClear();
      setToastMsg(null);

      if (target === 'A') {
        setOrigin(place);
        if (autoAdvance && !destination) {
          setPickingTarget('B');
        } else {
          setPickingTarget(null);
        }
      } else {
        setDestination(place);
        if (autoAdvance && !origin) {
          setPickingTarget('A');
        } else {
          setPickingTarget(null);
        }
      }
      setFitSignal((s) => s + 1);
    },
    [destination, origin, exitSampleAndClear],
  );

  const handleOpenSearch = (target: PointTarget) => {
    setSearchTarget(target);
    setSearchOpen(true);
  };

  const handleSelectLandmark = (target: PointTarget, landmark: HcmcLandmark) => {
    setSearchOpen(false);
    applyPoint(
      target,
      {
        id: landmark.id,
        label: landmark.name,
        subtitle: landmark.district,
        coords: landmark.coords,
        kind: 'landmark',
      },
      false,
    );
    const otherMissing = target === 'A' ? !destination : !origin;
    if (otherMissing) {
      showNotice(`Đã chọn ${landmark.name}. Hãy chọn thêm Điểm ${target === 'A' ? 'B' : 'A'}.`);
    }
  };

  const handleStartMapPick = (target: PointTarget) => {
    setSearchOpen(false);
    setPickingTarget(target);
    setSheetSnap('collapsed');
  };

  const handleMapPick = (coords: LatLon) => {
    if (!pickingTarget) return;
    applyPoint(
      pickingTarget,
      {
        label: pickingTarget === 'A' ? 'Điểm đã ghim A' : 'Điểm đã ghim B',
        coords,
        kind: 'pin',
      },
      true,
    );
  };

  const handlePinDrag = (target: PointTarget, coords: LatLon) => {
    applyPoint(
      target,
      {
        label: target === 'A' ? 'Điểm đã ghim A' : 'Điểm đã ghim B',
        coords,
        kind: 'pin',
      },
      false,
    );
    showNotice(`Đã dời Điểm ${target}. Kết quả cũ đã được xóa.`);
  };

  const handleSwap = () => {
    if (!origin && !destination) return;
    exitSampleAndClear();
    const prevA = origin;
    const prevB = destination;
    setOrigin(prevB ? { ...prevB, label: prevB.kind === 'pin' ? 'Điểm đã ghim A' : prevB.label } : null);
    setDestination(prevA ? { ...prevA, label: prevA.kind === 'pin' ? 'Điểm đã ghim B' : prevA.label } : null);
    setFitSignal((s) => s + 1);
  };

  const handleClearOne = (target: PointTarget) => {
    cancelInFlight();
    clearResults();
    if (target === 'A') {
      setOrigin(null);
      setInputMode(destination ? 'custom' : 'idle');
    } else {
      setDestination(null);
      setInputMode(origin ? 'custom' : 'idle');
    }
    setPickingTarget(null);
    setSearchOpen(false);
  };

  const handleClearBoth = () => {
    cancelInFlight();
    clearResults();
    setOrigin(null);
    setDestination(null);
    setInputMode('idle');
    setPickingTarget(null);
    setSearchOpen(false);
    setSheetSnap('half');
  };

  const handleStartSample = () => {
    void executeCompare({
      nextInputType: 'sample',
      nextMode: mode,
      nextTimeMode: timeMode,
      nextHhmm: customHhmm,
      nextDayOffset: customDayOffset,
      shouldFitMap: true,
    });
  };

  const handleRequestOpenSampleFromError = () => {
    if (inputMode === 'custom' && (origin || destination)) {
      setConfirmSampleOpen(true);
      return;
    }
    handleStartSample();
  };

  const handleModeChange = (nextMode: VehicleMode) => {
    if (nextMode === mode) return;
    setMode(nextMode);
    if (inputMode === 'sample') {
      void executeCompare({
        nextInputType: 'sample',
        nextMode,
        nextTimeMode: timeMode,
        nextHhmm: customHhmm,
        nextDayOffset: customDayOffset,
        shouldFitMap: false,
      });
    } else {
      cancelInFlight();
      setErrorState(null);
    }
  };

  const handleTimeModeChange = (nextTimeMode: TimeMode) => {
    setTimeMode(nextTimeMode);
    if (inputMode === 'sample') {
      void executeCompare({
        nextInputType: 'sample',
        nextMode: mode,
        nextTimeMode,
        nextHhmm: customHhmm,
        nextDayOffset: customDayOffset,
        shouldFitMap: false,
      });
    }
  };

  const handleCustomTimeChange = (hhmm: string, dayOffset: 0 | 1) => {
    setCustomHhmm(hhmm);
    setCustomDayOffset(dayOffset);
    if (inputMode === 'sample' && timeMode === 'custom') {
      void executeCompare({
        nextInputType: 'sample',
        nextMode: mode,
        nextTimeMode: 'custom',
        nextHhmm: hhmm,
        nextDayOffset: dayOffset,
        shouldFitMap: false,
      });
    }
  };

  const handleRetryLast = () => {
    if (isLoading) return;
    if (lastAttemptTypeRef.current === 'sample') {
      handleStartSample();
      return;
    }
    handleSubmitCompare();
  };

  const handleSubmitCompare = () => {
    if (isLoading) return;
    if (inputMode === 'sample') {
      handleStartSample();
      return;
    }
    if (!origin || !destination) return;
    if (arePointsTooClose(origin.coords, destination.coords)) {
      setErrorState({
        code: 'INVALID_REQUEST',
        title: 'Điểm A và điểm B đang trùng nhau',
        detail: 'Vui lòng chọn hai điểm cách nhau ít nhất 30 mét.',
        canUseSample: true,
        canRetry: false,
        canEditPoints: true,
      });
      return;
    }
    void executeCompare({
      nextInputType: 'custom',
      nextMode: mode,
      nextTimeMode: timeMode,
      nextHhmm: customHhmm,
      nextDayOffset: customDayOffset,
      nextOrigin: origin,
      nextDestination: destination,
      shouldFitMap: true,
    });
  };

  const routeLengthsM = useMemo(() => {
    const lengths: Record<string, number> = {};
    if (!validatedData) return lengths;
    for (const [rid, leadMap] of validatedData.byRouteLead.entries()) {
      const r0 = leadMap.get(0);
      if (r0) lengths[rid] = r0.length_m;
    }
    return lengths;
  }, [validatedData]);

  const analysis = useMemo(() => {
    if (!validatedData || !activeRouteId || !lastAsOfIso) return null;
    const rowsByLead = validatedData.byRouteLead.get(activeRouteId);
    if (!rowsByLead) return null;
    return analyzeRouteComparison(
      activeRouteId,
      rowsByLead,
      lastAsOfIso,
      timeMode === 'custom',
      validatedData.dk72.advice,
    );
  }, [validatedData, activeRouteId, lastAsOfIso, timeMode]);

  const topSourceLabel = useMemo(() => {
    if (uiSource) {
      return uiSource.route_source_label === 'Tuyến mẫu'
        ? 'Mẫu minh họa'
        : uiSource.route_source_label;
    }
    if (capabilities && !capabilities.live_routing_enabled) {
      return 'Demo · Chưa có API';
    }
    return 'Demo minh họa';
  }, [uiSource, capabilities]);

  const collapsedHint = useMemo(() => {
    if (isLoading) return 'Đang tải kết quả...';
    if (analysis) {
      const row = analysis.rows.find((r) => r.leadMin === selectedLead) ?? analysis.rows[0];
      return `Tuyến ${analysis.routeId} · ${row.travelText} · Đến ${row.arriveClock} (Chạm để xem chi tiết)`;
    }
    if (errorState) return 'Có thông báo lỗi · Chạm để xem';
    if (pickingTarget) return `Đang chọn Điểm ${pickingTarget} trên bản đồ`;
    return 'Chạm hoặc kéo để đổi độ cao bảng';
  }, [isLoading, analysis, selectedLead, errorState, pickingTarget]);

  const canSubmit = inputMode === 'sample' || Boolean(origin && destination);
  const currentSearchPlace = searchTarget === 'A' ? origin : destination;

  return (
    <div className="app-shell">
      <MapCanvas
        origin={origin}
        destination={destination}
        routes={validatedData?.routes ?? []}
        activeRouteId={activeRouteId}
        pickingTarget={pickingTarget}
        sheetSnap={sheetSnap}
        fitSignal={fitSignal}
        onMapPick={handleMapPick}
        onPinDrag={handlePinDrag}
        onSelectRoute={(rid) => {
          setActiveRouteId(rid);
        }}
        onFitRoute={() => setFitSignal((s) => s + 1)}
      />

      <FloatingRouteBar
        sourceLabel={topSourceLabel}
        origin={origin}
        destination={destination}
        pickingTarget={pickingTarget}
        onOpenSearch={handleOpenSearch}
        onSwap={handleSwap}
        onCancelPicking={() => setPickingTarget(null)}
      />

      <BottomSheet
        snap={sheetSnap}
        onSnapChange={setSheetSnap}
        collapsedHint={collapsedHint}
        compactIdle={inputMode === 'idle' && !analysis && !errorState}
      >
        {toastMsg && (
          <p className="advice-note" role="status" aria-live="polite" style={{ marginBottom: 8 }}>
            {toastMsg}
          </p>
        )}

        {errorState && (
          <div style={{ marginBottom: 12 }}>
            <ErrorRecoveryCard
              error={errorState}
              onRetry={handleRetryLast}
              onOpenSample={handleRequestOpenSampleFromError}
              onEditPoints={() => handleOpenSearch(!origin ? 'A' : 'B')}
            />
          </div>
        )}

        {inputMode === 'idle' && !analysis && !errorState && (
          <div className="entry-block">
            <h1 className="entry-heading">Đi ngay hay chờ 15–30 phút?</h1>
            <p className="entry-desc">
              So sánh giờ đến và phút ùn nặng minh họa, hoặc chọn điểm A/B trên bản đồ TP.HCM.
            </p>
            <div className="entry-actions">
              <button
                type="button"
                className="btn-primary"
                onClick={handleStartSample}
                disabled={isLoading}
              >
                <FlaskConical size={18} aria-hidden="true" />
                <span>Thử tuyến mẫu</span>
              </button>
              <button
                type="button"
                className="btn-secondary"
                onClick={() => handleStartMapPick('A')}
              >
                <Crosshair size={18} aria-hidden="true" />
                <span>Chọn trên bản đồ</span>
              </button>
            </div>
          </div>
        )}

        {analysis && uiSource && validatedData && (
          <>
            <ComparisonResultPanel
              uiSource={uiSource}
              dk72={validatedData.dk72}
              routes={validatedData.routes}
              routeLengthsM={routeLengthsM}
              activeRouteId={analysis.routeId}
              selectedLead={selectedLead}
              analysis={analysis}
              timeMode={timeMode}
              mode={mode}
              onSelectRoute={(rid) => setActiveRouteId(rid)}
              onSelectLead={(lead) => setSelectedLead(lead)}
            />
            <div className="result-edit-bar" style={{ marginTop: 12 }}>
              <TripControls
                mode={mode}
                timeMode={timeMode}
                customHhmm={customHhmm}
                customDayOffset={customDayOffset}
                canSubmit={canSubmit}
                isLoading={isLoading}
                submitLabel="Cập nhật so sánh"
                onModeChange={handleModeChange}
                onTimeModeChange={handleTimeModeChange}
                onCustomTimeChange={handleCustomTimeChange}
                onSubmit={handleSubmitCompare}
                onCancelLoading={cancelInFlight}
              />
            </div>
          </>
        )}

        {inputMode !== 'idle' && !analysis && (
          <TripControls
            mode={mode}
            timeMode={timeMode}
            customHhmm={customHhmm}
            customDayOffset={customDayOffset}
            canSubmit={canSubmit}
            isLoading={isLoading}
            onModeChange={handleModeChange}
            onTimeModeChange={handleTimeModeChange}
            onCustomTimeChange={handleCustomTimeChange}
            onSubmit={handleSubmitCompare}
            onCancelLoading={cancelInFlight}
          />
        )}
      </BottomSheet>

      <PlaceSearchDialog
        isOpen={searchOpen}
        target={searchTarget}
        currentPlace={currentSearchPlace}
        hasAnyPlace={Boolean(origin || destination)}
        onClose={() => setSearchOpen(false)}
        onSelectLandmark={handleSelectLandmark}
        onPickOnMap={handleStartMapPick}
        onClearOne={handleClearOne}
        onClearBoth={handleClearBoth}
      />

      <ConfirmReplaceModal
        isOpen={confirmSampleOpen}
        onCancel={() => setConfirmSampleOpen(false)}
        onConfirm={() => {
          setConfirmSampleOpen(false);
          handleStartSample();
        }}
      />
    </div>
  );
}
