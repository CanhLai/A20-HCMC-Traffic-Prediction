import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Crosshair, FlaskConical } from 'lucide-react';
import { BottomSheet } from './components/BottomSheet';
import { ComparisonResultPanel } from './components/ComparisonResultPanel';
import { ConfirmReplaceModal } from './components/ConfirmReplaceModal';
import { DeadlineDialog } from './components/DeadlineDialog';
import { ErrorRecoveryCard } from './components/ErrorRecoveryCard';
import { FloatingRouteBar } from './components/FloatingRouteBar';
import { MapCanvas } from './components/MapCanvas';
import { PlaceSearchDialog } from './components/PlaceSearchDialog';
import { TimePickerDialog } from './components/TimePickerDialog';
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
  DemoScenarioSummary,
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
import {
  ApiRequestError,
  requestCompare,
} from './services/compareApi';
import { loadStartup } from './services/startup';

const DEFAULT_CUSTOM_TIME = '17:00';
const DEFAULT_SYNTHETIC_WARNING =
  'Đây là tuyến hình học giả định, không phải đường thật. ETA/ùn tắc chỉ minh họa, không dùng dẫn đường.';

/**
 * Atomic snapshot of the last successfully verified comparison.
 * UI results ALWAYS render from this committed object so canceling an in-flight
 * vehicle/time update can NEVER pair a new label with old numbers (P0.1 fix).
 */
interface CommittedComparison {
  requestId: string;
  inputType: 'sample' | 'custom';
  scenarioId: string | null;
  scenarioMeta: DemoScenarioSummary | null;
  mode: VehicleMode;
  timeMode: TimeMode;
  asOfIso: string;
  customHhmm: string;
  customDayOffset: 0 | 1;
  uiSource: UiSourceInfo;
  validated: ValidatedCompareData;
  activeRouteId: string;
  selectedLead: 0 | 15 | 30;
}

export default function App() {
  const [capabilities, setCapabilities] = useState<CapabilitiesResponse | null>(null);
  const [startupAttempt, setStartupAttempt] = useState(0);
  const [startupFailed, setStartupFailed] = useState(false);
  const modelMode = capabilities?.backend === 'model';
  const [demoRoutes, setDemoRoutes] = useState<DemoScenarioSummary[]>([]);
  const [demoWarning, setDemoWarning] = useState<string>(DEFAULT_SYNTHETIC_WARNING);
  const [inputMode, setInputMode] = useState<InputMode>('idle');
  const [origin, setOrigin] = useState<SelectedPlace | null>(null);
  const [destination, setDestination] = useState<SelectedPlace | null>(null);

  // Draft controls (user's current intent)
  const [draftMode, setDraftMode] = useState<VehicleMode>('motorcycle');
  const [draftTimeMode, setDraftTimeMode] = useState<TimeMode>('now');
  const [draftCustomHhmm, setDraftCustomHhmm] = useState<string>(DEFAULT_CUSTOM_TIME);
  const [draftCustomDayOffset, setDraftCustomDayOffset] = useState<0 | 1>(() =>
    isTimePastTodayHcmc(DEFAULT_CUSTOM_TIME, getNowHcmcParts()) ? 1 : 0,
  );

  // Committed result snapshot
  const [committed, setCommitted] = useState<CommittedComparison | null>(null);

  // Client-side optional deadline (never triggers API calls)
  const [deadlineIso, setDeadlineIso] = useState<string | null>(null);

  const [sheetSnap, setSheetSnap] = useState<SheetSnap>('half');
  const [isEditingRoute, setIsEditingRoute] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchTarget, setSearchTarget] = useState<PointTarget>('A');
  const [timeDialogOpen, setTimeDialogOpen] = useState(false);
  const [deadlineDialogOpen, setDeadlineDialogOpen] = useState(false);
  const [pickingTarget, setPickingTarget] = useState<PointTarget | null>(null);
  const [confirmSampleOpen, setConfirmSampleOpen] = useState(false);

  const [isLoading, setIsLoading] = useState(false);
  const [errorState, setErrorState] = useState<UiErrorState | null>(null);
  const [fitSignal, setFitSignal] = useState(0);
  const [markerSyncVersion, setMarkerSyncVersion] = useState(0);
  const [toastMsg, setToastMsg] = useState<string | null>(null);

  const requestCounterRef = useRef(0);
  const abortControllerRef = useRef<AbortController | null>(null);
  const toastTimerRef = useRef<number | null>(null);
  const lastAttemptTypeRef = useRef<'sample' | 'custom'>('sample');
  const lastScenarioIdRef = useRef<string | null>(null);
  const committedRef = useRef<CommittedComparison | null>(null);
  committedRef.current = committed;

  const showNotice = useCallback((msg: string) => {
    setToastMsg(msg);
    if (toastTimerRef.current !== null) {
      window.clearTimeout(toastTimerRef.current);
    }
    toastTimerRef.current = window.setTimeout(() => setToastMsg(null), 3600);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const timeout = window.setTimeout(() => {
      controller.abort();
      setStartupFailed(true);
    }, 12_000);
    loadStartup(controller.signal)
      .then(({ caps, catalog }) => {
        if (controller.signal.aborted) return;
        setCapabilities(caps);
        setDemoRoutes(catalog.scenarios);
        if (catalog.warning) setDemoWarning(catalog.warning);
      })
      .catch(() => {
        if (!controller.signal.aborted) setStartupFailed(true);
      })
      .finally(() => window.clearTimeout(timeout));
    return () => {
      window.clearTimeout(timeout);
      controller.abort();
      abortControllerRef.current?.abort();
      if (toastTimerRef.current !== null) window.clearTimeout(toastTimerRef.current);
    };
  }, [startupAttempt]);

  const abortOnly = useCallback(() => {
    requestCounterRef.current += 1;
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    setIsLoading(false);
  }, []);

  // User-initiated Cancel restores draft inputs back to the committed snapshot atomically (P0.1 fix).
  const handleCancelInFlight = useCallback(() => {
    abortOnly();
    const prev = committedRef.current;
    if (prev) {
      lastScenarioIdRef.current = prev.scenarioId;
      setDraftMode(prev.mode);
      setDraftTimeMode(prev.timeMode);
      setDraftCustomHhmm(prev.customHhmm);
      setDraftCustomDayOffset(prev.customDayOffset);
      showNotice('Đã hủy cập nhật. Giữ nguyên kết quả trước đó.');
    }
  }, [abortOnly, showNotice]);

  const clearResults = useCallback(() => {
    setCommitted(null);
    setErrorState(null);
    setIsEditingRoute(false);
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
      nextScenarioId?: string | null;
      nextMode: VehicleMode;
      nextTimeMode: TimeMode;
      nextHhmm: string;
      nextDayOffset: 0 | 1;
      nextOrigin?: SelectedPlace | null;
      nextDestination?: SelectedPlace | null;
      shouldFitMap?: boolean;
    }) => {
      if (!capabilities || (modelMode && (opts.nextInputType !== 'sample' || !opts.nextScenarioId))) return;
      abortOnly();
      lastAttemptTypeRef.current = opts.nextInputType;
      const targetScenarioId = opts.nextInputType === 'sample' ? (opts.nextScenarioId ?? null) : null;
      lastScenarioIdRef.current = targetScenarioId;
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
                ...(targetScenarioId ? { scenario_id: targetScenarioId } : {}),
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

        if (currentReqId !== requestCounterRef.current) {
          return;
        }

        // Future-proofing from Section 4: verify response input_type matches request.
        if (resp.input_type !== opts.nextInputType) {
          throw new Error('Loại dữ liệu phản hồi không khớp với yêu cầu đã gửi.');
        }

        if ((resp.scenario_id ?? null) !== targetScenarioId ||
            (targetScenarioId && (resp.scenario_meta?.id !== targetScenarioId || resp.mode !== opts.nextMode))) {
          throw new Error('Kịch bản hoặc phương tiện trả về không khớp yêu cầu.');
        }
        if (modelMode && (resp.dk72_response?.source !== 'synthetic' || !targetScenarioId ||
            resp.ui_source?.route_source_kind !== 'fixture' || resp.ui_source.is_real_traffic !== false ||
            resp.ui_source.is_verified_routing !== false || resp.scenario_meta?.not_actual_road !== true ||
            resp.display_routes?.[0]?.access_verified !== false || resp.dk72_response.advice !== null ||
            resp.dk72_response.status !== 'single_route' || resp.display_routes?.length !== 1 ||
            resp.display_routes[0]?.route_id !== 'R0')) {
          throw new Error('Nguồn dự báo hoặc tuyến mô phỏng không hợp lệ.');
        }

        const validated = validateDk72Response(
          resp.dk72_response,
          resp.display_routes,
          opts.nextMode,
          asOfIso,
        );

        const firstRoute: DisplayRoute = validated.routes[0];
        const prev = committedRef.current;
        const nextActiveRouteId =
          prev && validated.byRouteLead.has(prev.activeRouteId)
            ? prev.activeRouteId
            : firstRoute.route_id;
        const nextSelectedLead: 0 | 15 | 30 = prev ? prev.selectedLead : 0;
        const nextScenarioMeta = resp.scenario_meta ?? null;

        setInputMode(resp.input_type);
        setCommitted({
          requestId: resp.request_id,
          inputType: resp.input_type,
          scenarioId: resp.scenario_id ?? null,
          scenarioMeta: nextScenarioMeta,
          mode: opts.nextMode,
          timeMode: opts.nextTimeMode,
          asOfIso,
          customHhmm: opts.nextHhmm,
          customDayOffset: opts.nextDayOffset,
          uiSource: resp.ui_source,
          validated,
          activeRouteId: nextActiveRouteId,
          selectedLead: nextSelectedLead,
        });

        setDraftMode(opts.nextMode);
        setDraftTimeMode(opts.nextTimeMode);
        setDraftCustomHhmm(opts.nextHhmm);
        setDraftCustomDayOffset(opts.nextDayOffset);

        if (resp.input_type === 'sample') {
          setOrigin({
            label: nextScenarioMeta ? nextScenarioMeta.origin : 'Điểm đầu tuyến mẫu (A)',
            coords: firstRoute.origin,
            kind: 'sample',
          });
          setDestination({
            label: nextScenarioMeta ? nextScenarioMeta.destination : 'Điểm cuối tuyến mẫu (B)',
            coords: firstRoute.destination,
            kind: 'sample',
          });
          setMarkerSyncVersion((v) => v + 1);
        }

        setPickingTarget(null);
        setIsEditingRoute(false);
        setSheetSnap((prevSnap) => (prevSnap === 'collapsed' ? 'half' : prevSnap));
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
        // Drop the previous endpoints when the failed request targets a different scenario.
        if (modelMode && committedRef.current?.scenarioId !== targetScenarioId) {
          setOrigin(null);
          setDestination(null);
          setInputMode('idle');
        }
        setDeadlineDialogOpen(false);
        setCommitted(null);
        setIsEditingRoute(false);

        if (modelMode) {
          const failure = err instanceof ApiRequestError ? err.uiError : null;
          setErrorState({
            code: failure?.code ?? 'DK72_INVALID_RESULT',
            title: failure?.title ?? 'Dữ liệu dự báo không hợp lệ',
            detail: `${targetScenarioId} · ${opts.nextMode === 'passenger' ? 'Ô tô' : 'Xe máy'} · ${asOfIso.slice(11, 16)}. ${failure?.detail ?? 'Kết quả không khớp yêu cầu hoặc phạm vi mô phỏng.'}`,
            canUseSample: false, canRetry: true, canEditPoints: false,
          });
        } else if (err instanceof ApiRequestError) {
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
    [abortOnly, capabilities, computeEffectiveAsOf, modelMode],
  );

  // Escape key closes top-most layer first
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return;
      if (confirmSampleOpen) {
        setConfirmSampleOpen(false);
      } else if (deadlineDialogOpen) {
        setDeadlineDialogOpen(false);
      } else if (timeDialogOpen) {
        setTimeDialogOpen(false);
      } else if (searchOpen) {
        setSearchOpen(false);
      } else if (pickingTarget) {
        setPickingTarget(null);
      } else if (isEditingRoute) {
        setIsEditingRoute(false);
        setSheetSnap('half');
      } else if (sheetSnap === 'expanded') {
        setSheetSnap('half');
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [
    confirmSampleOpen,
    deadlineDialogOpen,
    timeDialogOpen,
    searchOpen,
    pickingTarget,
    isEditingRoute,
    sheetSnap,
  ]);

  const exitSampleAndClear = useCallback(() => {
    abortOnly();
    clearResults();
    lastScenarioIdRef.current = null;
    setInputMode('custom');
  }, [abortOnly, clearResults]);

  // Returns true if accepted, false if rejected (P0.2 fix: never clear state or emit success when rejected!).
  const applyPoint = useCallback(
    (target: PointTarget, place: SelectedPlace, autoAdvance: boolean): boolean => {
      const other = target === 'A' ? destination : origin;
      if (other && arePointsTooClose(place.coords, other.coords)) {
        // Snap rejected marker back to its confirmed coordinates while keeping old route/results intact.
        setMarkerSyncVersion((v) => v + 1);
        showNotice('Điểm A và điểm B phải cách nhau ít nhất 30 m. Đã giữ nguyên vị trí cũ.');
        return false;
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
      setMarkerSyncVersion((v) => v + 1);
      setFitSignal((s) => s + 1);
      return true;
    },
    [destination, origin, exitSampleAndClear, showNotice],
  );

  const handleOpenSearch = (target: PointTarget) => {
    setSearchTarget(target);
    setSearchOpen(true);
  };

  const handleSelectLandmark = (target: PointTarget, landmark: HcmcLandmark) => {
    setSearchOpen(false);
    const accepted = applyPoint(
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
    if (!accepted) return;
    const otherMissing = target === 'A' ? !destination : !origin;
    if (otherMissing) {
      showNotice(`Đã chọn ${landmark.name}. Hãy chọn thêm Điểm ${target === 'A' ? 'B' : 'A'}.`);
    }
  };

  const handleStartMapPick = (target: PointTarget) => {
    if (isLoading) handleCancelInFlight();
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
    const accepted = applyPoint(
      target,
      {
        label: target === 'A' ? 'Điểm đã ghim A' : 'Điểm đã ghim B',
        coords,
        kind: 'pin',
      },
      false,
    );
    if (accepted) {
      showNotice(`Đã dời Điểm ${target}. Kết quả cũ đã được xóa.`);
    }
  };

  const handleSwap = () => {
    if (inputMode === 'sample') {
      showNotice('Tuyến mẫu chỉ hỗ trợ một chiều từ A đến B.');
      return;
    }
    if (!origin && !destination) return;
    exitSampleAndClear();
    const prevA = origin;
    const prevB = destination;
    setOrigin(
      prevB
        ? { ...prevB, label: prevB.kind === 'pin' ? 'Điểm đã ghim A' : prevB.label }
        : null,
    );
    setDestination(
      prevA
        ? { ...prevA, label: prevA.kind === 'pin' ? 'Điểm đã ghim B' : prevA.label }
        : null,
    );
    setMarkerSyncVersion((v) => v + 1);
    setFitSignal((s) => s + 1);
  };

  const handleClearOne = (target: PointTarget) => {
    abortOnly();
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
    setMarkerSyncVersion((v) => v + 1);
  };

  const handleClearBoth = () => {
    abortOnly();
    clearResults();
    lastScenarioIdRef.current = null;
    setOrigin(null);
    setDestination(null);
    setDeadlineIso(null);
    setInputMode('idle');
    setPickingTarget(null);
    setSearchOpen(false);
    setSheetSnap('half');
    setToastMsg(null);
    setMarkerSyncVersion((v) => v + 1);
  };

  const handleSelectScenario = (scenarioId: string | null) => {
    void executeCompare({
      nextInputType: 'sample',
      nextScenarioId: scenarioId,
      nextMode: draftMode,
      nextTimeMode: draftTimeMode,
      nextHhmm: draftCustomHhmm,
      nextDayOffset: draftCustomDayOffset,
      shouldFitMap: true,
    });
  };

  const handleStartSample = () => {
    handleSelectScenario(modelMode ? 'S01' : null);
  };

  const handleRequestOpenSampleFromError = () => {
    if (inputMode === 'custom' && (origin || destination)) {
      setConfirmSampleOpen(true);
      return;
    }
    handleStartSample();
  };

  const handleModeChange = (nextMode: VehicleMode) => {
    setDraftMode(nextMode);
    if (inputMode === 'sample') {
      if (committed && committed.mode === nextMode && isLoading) {
        handleCancelInFlight();
        return;
      }
      if (committed && committed.mode === nextMode && !isLoading) {
        return;
      }
      void executeCompare({
        nextInputType: 'sample',
        nextScenarioId: lastScenarioIdRef.current,
        nextMode,
        nextTimeMode: draftTimeMode,
        nextHhmm: draftCustomHhmm,
        nextDayOffset: draftCustomDayOffset,
        shouldFitMap: false,
      });
    } else if (inputMode === 'custom' && committed && origin && destination) {
      if (committed.mode === nextMode && isLoading) {
        handleCancelInFlight();
        return;
      }
      if (committed.mode === nextMode && !isLoading) {
        return;
      }
      void executeCompare({
        nextInputType: 'custom',
        nextMode,
        nextTimeMode: draftTimeMode,
        nextHhmm: draftCustomHhmm,
        nextDayOffset: draftCustomDayOffset,
        nextOrigin: origin,
        nextDestination: destination,
        shouldFitMap: false,
      });
    } else {
      abortOnly();
      setErrorState(null);
    }
  };

  const handleTimeModeChange = (nextTimeMode: TimeMode) => {
    setDraftTimeMode(nextTimeMode);
    if (inputMode === 'sample') {
      void executeCompare({
        nextInputType: 'sample',
        nextScenarioId: lastScenarioIdRef.current,
        nextMode: draftMode,
        nextTimeMode,
        nextHhmm: draftCustomHhmm,
        nextDayOffset: draftCustomDayOffset,
        shouldFitMap: false,
      });
    } else if (inputMode === 'custom' && committed && origin && destination) {
      void executeCompare({
        nextInputType: 'custom',
        nextMode: draftMode,
        nextTimeMode,
        nextHhmm: draftCustomHhmm,
        nextDayOffset: draftCustomDayOffset,
        nextOrigin: origin,
        nextDestination: destination,
        shouldFitMap: false,
      });
    }
  };

  const handleCustomTimeChange = (hhmm: string, dayOffset: 0 | 1) => {
    setDraftCustomHhmm(hhmm);
    setDraftCustomDayOffset(dayOffset);
    setDraftTimeMode('custom');
    if (inputMode === 'sample') {
      void executeCompare({
        nextInputType: 'sample',
        nextScenarioId: lastScenarioIdRef.current,
        nextMode: draftMode,
        nextTimeMode: 'custom',
        nextHhmm: hhmm,
        nextDayOffset: dayOffset,
        shouldFitMap: false,
      });
    } else if (inputMode === 'custom' && committed && origin && destination) {
      void executeCompare({
        nextInputType: 'custom',
        nextMode: draftMode,
        nextTimeMode: 'custom',
        nextHhmm: hhmm,
        nextDayOffset: dayOffset,
        nextOrigin: origin,
        nextDestination: destination,
        shouldFitMap: false,
      });
    }
  };

  const handleRetryLast = () => {
    if (isLoading) return;
    if (lastAttemptTypeRef.current === 'sample') {
      handleSelectScenario(lastScenarioIdRef.current);
      return;
    }
    handleSubmitCompare();
  };

  const handleSubmitCompare = () => {
    if (isLoading) return;
    if (inputMode === 'sample') {
      handleSelectScenario(committed ? committed.scenarioId : lastScenarioIdRef.current);
      return;
    }
    if (!origin || !destination) return;
    if (arePointsTooClose(origin.coords, destination.coords)) {
      showNotice('Điểm A và điểm B phải cách nhau ít nhất 30 m.');
      return;
    }
    void executeCompare({
      nextInputType: 'custom',
      nextMode: draftMode,
      nextTimeMode: draftTimeMode,
      nextHhmm: draftCustomHhmm,
      nextDayOffset: draftCustomDayOffset,
      nextOrigin: origin,
      nextDestination: destination,
      shouldFitMap: true,
    });
  };

  const routeLengthsM = useMemo(() => {
    const lengths: Record<string, number> = {};
    if (!committed) return lengths;
    for (const [rid, leadMap] of committed.validated.byRouteLead.entries()) {
      const r0 = leadMap.get(0);
      if (r0) lengths[rid] = r0.length_m;
    }
    return lengths;
  }, [committed]);

  const analysis = useMemo(() => {
    if (!committed) return null;
    const rowsByLead = committed.validated.byRouteLead.get(committed.activeRouteId);
    if (!rowsByLead) return null;
    return analyzeRouteComparison(
      committed.activeRouteId,
      rowsByLead,
      committed.asOfIso,
      committed.timeMode === 'custom',
      committed.validated.dk72.advice,
    );
  }, [committed]);

  const topSourceLabel = useMemo(() => {
    if (committed) {
      return committed.uiSource.badge_text;
    }
    if (capabilities?.backend === 'model') return 'AI · synthetic';
    if (capabilities?.live_routing_enabled) {
      return 'Tuyến thật (probe) · Giờ thử';
    }
    if (capabilities && !capabilities.live_routing_enabled) {
      return 'Chỉ tính tuyến mẫu';
    }
    return 'Demo minh họa';
  }, [committed, capabilities]);

  const collapsedHint = useMemo(() => {
    if (isLoading) return 'Đang tải kết quả...';
    if (analysis && committed) {
      const row =
        analysis.rows.find((r) => r.leadMin === committed.selectedLead) ?? analysis.rows[0];
      return `Đến ${row.arriveClock} · ${row.travelText} (Chạm để xem 3 mốc)`;
    }
    if (errorState) return 'Có thông báo lỗi · Chạm để xem';
    if (pickingTarget) return `Đang chọn Điểm ${pickingTarget} trên bản đồ`;
    return 'Chạm hoặc kéo để đổi độ cao bảng';
  }, [isLoading, analysis, committed, errorState, pickingTarget]);

  const canSubmit = inputMode === 'sample' || Boolean(origin && destination);
  const currentSearchPlace = searchTarget === 'A' ? origin : destination;
  const routingDisabled = capabilities ? !capabilities.live_routing_enabled : true;

  return (
    <main className="app-shell">
      <MapCanvas
        origin={origin}
        destination={destination}
        routes={committed?.validated.routes ?? []}
        activeRouteId={committed?.activeRouteId ?? null}
        pickingTarget={pickingTarget}
        fitSignal={fitSignal}
        sheetSnap={sheetSnap}
        markerSyncVersion={markerSyncVersion}
        onMapPick={handleMapPick}
        onPinDrag={handlePinDrag}
        onSelectRoute={(rid) => {
          setCommitted((prev) => (prev ? { ...prev, activeRouteId: rid } : prev));
        }}
        onFitRoute={() => setFitSignal((s) => s + 1)}
      />

      <FloatingRouteBar
        sourceLabel={topSourceLabel}
        compactTitle={committed?.scenarioId ?? 'A → B'}
        origin={origin}
        destination={destination}
        pickingTarget={pickingTarget}
        hasResult={Boolean(analysis)}
        isSampleMode={inputMode === 'sample'}
        isProbeMode={committed?.uiSource.route_source_kind === 'probe'}
        isEditingRoute={isEditingRoute}
        onToggleEditRoute={(editing) => {
          setIsEditingRoute(editing);
          setSheetSnap(editing ? 'collapsed' : 'half');
        }}
        onOpenSearch={handleOpenSearch}
        onSwap={handleSwap}
        onCancelPicking={() => setPickingTarget(null)}
      />

      <BottomSheet
        snap={sheetSnap}
        onSnapChange={setSheetSnap}
        collapsedHint={collapsedHint}
        modelMode={modelMode || committed?.validated.dk72.source === 'synthetic'}
        compactIdle={inputMode === 'idle' && !analysis && !errorState}
        hasResult={Boolean(analysis)}
      >
        {!capabilities && (startupFailed ? (
          <div className="error-card" role="alert">
            <strong>Không tải được cấu hình hoặc danh mục tuyến.</strong>
            <span>Kiểm tra máy chủ cục bộ rồi thử lại. Chưa thể dự báo.</span>
            <button type="button" className="btn-secondary" onClick={() => {
              setStartupFailed(false);
              setStartupAttempt((attempt) => attempt + 1);
            }}>Thử lại</button>
          </div>
        ) : <p role="status">Đang tải cấu hình và danh mục tuyến…</p>)}
        {isLoading && !committed && (modelMode || inputMode === 'idle') && (
          <div className="update-loading-bar" role="status">
            <span className="spinner spinner--dark" aria-hidden="true" />
            <span className="update-loading-text">Đang tính 3 mốc giờ…</span>
            <button type="button" className="update-cancel-btn" onClick={handleCancelInFlight}>Hủy</button>
          </div>
        )}
        {toastMsg && (
          <p className="inline-notice" role="status" aria-live="polite">
            {toastMsg}
          </p>
        )}

        {errorState && (
          <div style={{ marginBottom: 10 }}>
            <ErrorRecoveryCard
              error={errorState}
              onRetry={handleRetryLast}
              onOpenSample={handleRequestOpenSampleFromError}
              onEditPoints={() => handleOpenSearch(!origin ? 'A' : 'B')}
            />
          </div>
        )}

        {modelMode && !analysis && (errorState || inputMode !== 'idle') && (
          <>
            {!errorState && inputMode === 'custom' && (
              <p className="entry-desc">Ghim tùy chọn chỉ để xem vị trí. Chỉ S01–S10 có dự báo mô phỏng.</p>
            )}
            <button type="button" className="btn-secondary" onClick={handleClearBoth}>
              Quay lại chọn tuyến mô phỏng
            </button>
          </>
        )}
        {capabilities && inputMode === 'idle' && !analysis && !errorState && (
          <div className="entry-block">
            <h1 className="entry-heading">Đi ngay hay chờ 15–30 phút?</h1>
            <p className="entry-desc">
              So sánh giờ đến và phút ùn nặng minh họa trước khi xuất phát.
            </p>
            <div className="entry-actions">
              <button
                type="button"
                className="btn-primary"
                onClick={handleStartSample}
                disabled={isLoading}
              >
                <FlaskConical size={18} aria-hidden="true" />
                <span>{modelMode ? 'Thử tuyến S01' : 'Thử tuyến mẫu'}</span>
              </button>
              {demoRoutes.length > 0 && (
                <div className="scenario-picker-block">
                  <label htmlFor="demo-scenario-select" className="sr-only">
                    10 tuyến mô phỏng
                  </label>
                  <select
                    id="demo-scenario-select"
                    className="scenario-select"
                    aria-label="10 tuyến mô phỏng"
                    value=""
                    onChange={(e) => {
                      const val = e.target.value;
                      if (val) handleSelectScenario(val);
                    }}
                  >
                    <option value="">10 tuyến mô phỏng (S01–S10)…</option>
                    {demoRoutes.map((sc) => (
                      <option key={sc.id} value={sc.id}>
                        {sc.id} · {sc.label}
                      </option>
                    ))}
                  </select>
                </div>
              )}
              <button
                type="button"
                className="btn-secondary"
                onClick={() => handleStartMapPick('A')}
              >
                <Crosshair size={18} aria-hidden="true" />
                <span>Chọn trên bản đồ</span>
              </button>
              {!modelMode && demoRoutes.length > 0 && (
                <p className="synthetic-warning-banner" role="note">
                  {demoWarning}
                </p>
              )}
              {modelMode ? (
                <p className="entry-limitation">Chỉ tính giờ trên S01–S10. Ghim tùy chọn chỉ để xem bản đồ.</p>
              ) : routingDisabled ? (
                <p className="entry-limitation">
                  Bạn có thể đặt ghim. Bản này chỉ tính giờ cho tuyến mẫu.
                </p>
              ) : (
                <p className="entry-limitation">
                  Hỗ trợ tìm tuyến thật (probe) với thời gian mô phỏng thử (mock).
                </p>
              )}
            </div>
          </div>
        )}

        {analysis && committed && (
          <ComparisonResultPanel
            uiSource={committed.uiSource}
            dk72={committed.validated.dk72}
            routes={committed.validated.routes}
            routeLengthsM={routeLengthsM}
            activeRouteId={committed.activeRouteId}
            selectedLead={committed.selectedLead}
            analysis={analysis}
            committedMode={committed.mode}
            committedTimeMode={committed.timeMode}
            committedAsOfIso={committed.asOfIso}
            draftMode={draftMode}
            isLoadingUpdate={isLoading}
            deadlineIso={deadlineIso}
            demoScenarios={demoRoutes}
            activeScenarioId={committed.scenarioId}
            demoWarning={demoWarning}
            onSelectScenario={handleSelectScenario}
            onSelectRoute={(rid) => {
              setCommitted((prev) => (prev ? { ...prev, activeRouteId: rid } : prev));
            }}
            onSelectLead={(lead) => {
              setCommitted((prev) => (prev ? { ...prev, selectedLead: lead } : prev));
            }}
            onDraftModeChange={handleModeChange}
            onOpenTimePicker={() => setTimeDialogOpen(true)}
            onOpenDeadline={() => setDeadlineDialogOpen(true)}
            onClearDeadline={() => setDeadlineIso(null)}
            onCancelUpdate={handleCancelInFlight}
          />
        )}

        {capabilities && !modelMode && inputMode !== 'idle' && !analysis && (
          <TripControls
            mode={draftMode}
            timeMode={draftTimeMode}
            customHhmm={draftCustomHhmm}
            customDayOffset={draftCustomDayOffset}
            canSubmit={canSubmit}
            isLoading={isLoading}
            onModeChange={handleModeChange}
            onTimeModeChange={handleTimeModeChange}
            onCustomTimeChange={handleCustomTimeChange}
            onSubmit={handleSubmitCompare}
            onCancelLoading={handleCancelInFlight}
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

      <TimePickerDialog
        isOpen={timeDialogOpen}
        timeMode={draftTimeMode}
        customHhmm={draftCustomHhmm}
        customDayOffset={draftCustomDayOffset}
        onClose={() => setTimeDialogOpen(false)}
        onSelectNow={() => handleTimeModeChange('now')}
        onSelectCustom={handleCustomTimeChange}
      />

      {committed && (
        <DeadlineDialog
          isOpen={deadlineDialogOpen}
          baseAsOfIso={committed.asOfIso}
          currentDeadlineIso={deadlineIso}
          onClose={() => setDeadlineDialogOpen(false)}
          onApply={(iso) => setDeadlineIso(iso)}
          onClear={() => setDeadlineIso(null)}
        />
      )}

      <ConfirmReplaceModal
        isOpen={confirmSampleOpen}
        onCancel={() => setConfirmSampleOpen(false)}
        onConfirm={() => {
          setConfirmSampleOpen(false);
          handleStartSample();
        }}
      />
    </main>
  );
}
