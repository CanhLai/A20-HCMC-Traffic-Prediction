import { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { LocateFixed, RefreshCw, WifiOff } from 'lucide-react';
import { geoJsonLineToLatLngs } from '../domain/geo';
import type { DisplayRoute, LatLon, PointTarget, SelectedPlace } from '../domain/types';

const HCMC_CENTER: [number, number] = [10.7769, 106.7009];
const TILE_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
const TILE_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap</a> contributors';

interface MapCanvasProps {
  origin: SelectedPlace | null;
  destination: SelectedPlace | null;
  routes: DisplayRoute[];
  activeRouteId: string | null;
  pickingTarget: PointTarget | null;
  fitSignal: number;
  markerSyncVersion: number;
  onMapPick: (coords: LatLon) => void;
  onPinDrag: (target: PointTarget, coords: LatLon) => void;
  onSelectRoute: (routeId: string) => void;
  onFitRoute: () => void;
}

function createPinIcon(label: PointTarget, coords: LatLon): L.DivIcon {
  return L.divIcon({
    className: 'dk-pin-icon',
    html: `<div class="dk-pin dk-pin--${label.toLowerCase()}" data-lat="${coords.lat.toFixed(6)}" data-lon="${coords.lon.toFixed(6)}" aria-hidden="true">${label}</div>`,
    iconSize: [34, 34],
    iconAnchor: [17, 17],
  });
}

function syncPinDataset(marker: L.Marker, coords: LatLon) {
  const el = marker.getElement()?.querySelector('.dk-pin');
  if (el) {
    el.setAttribute('data-lat', coords.lat.toFixed(6));
    el.setAttribute('data-lon', coords.lon.toFixed(6));
  }
}

export function MapCanvas({
  origin,
  destination,
  routes,
  activeRouteId,
  pickingTarget,
  fitSignal,
  markerSyncVersion,
  onMapPick,
  onPinDrag,
  onSelectRoute,
  onFitRoute,
}: MapCanvasProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const tileLayerRef = useRef<L.TileLayer | null>(null);
  const markerARef = useRef<L.Marker | null>(null);
  const markerBRef = useRef<L.Marker | null>(null);
  const routeLayerGroupRef = useRef<L.LayerGroup | null>(null);

  const gestureActiveRef = useRef(false);
  const gestureCooldownRef = useRef<number | null>(null);
  const tileErrorsRef = useRef(0);
  const [tilesFailed, setTilesFailed] = useState(false);

  const pickingRef = useRef(pickingTarget);
  pickingRef.current = pickingTarget;

  const onMapPickRef = useRef(onMapPick);
  onMapPickRef.current = onMapPick;

  const onPinDragRef = useRef(onPinDrag);
  onPinDragRef.current = onPinDrag;

  const onSelectRouteRef = useRef(onSelectRoute);
  onSelectRouteRef.current = onSelectRoute;

  const mountTileLayer = (map: L.Map) => {
    if (tileLayerRef.current) {
      tileLayerRef.current.remove();
    }
    tileErrorsRef.current = 0;
    setTilesFailed(false);
    const layer = L.tileLayer(TILE_URL, {
      attribution: TILE_ATTRIBUTION,
      maxZoom: 19,
    });
    layer.on('tileload', () => {
      if (tileErrorsRef.current > 0) {
        tileErrorsRef.current = 0;
        setTilesFailed(false);
      }
    });
    layer.on('tileerror', () => {
      tileErrorsRef.current += 1;
      if (tileErrorsRef.current >= 3) {
        setTilesFailed(true);
      }
    });
    layer.addTo(map);
    tileLayerRef.current = layer;
  };

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: HCMC_CENTER,
      zoom: 13,
      zoomControl: true,
      attributionControl: true,
      tapTolerance: 15,
    });
    map.zoomControl.setPosition('topright');

    mountTileLayer(map);
    routeLayerGroupRef.current = L.layerGroup().addTo(map);

    const markGestureStart = () => {
      gestureActiveRef.current = true;
      if (gestureCooldownRef.current !== null) {
        window.clearTimeout(gestureCooldownRef.current);
      }
    };
    const markGestureEnd = () => {
      if (gestureCooldownRef.current !== null) {
        window.clearTimeout(gestureCooldownRef.current);
      }
      gestureCooldownRef.current = window.setTimeout(() => {
        gestureActiveRef.current = false;
      }, 150);
    };

    map.on('dragstart zoomstart', markGestureStart);
    map.on('dragend zoomend', markGestureEnd);

    // Only place a pin when explicitly in picking mode and NOT panning/zooming.
    map.on('click', (ev: L.LeafletMouseEvent) => {
      if (!pickingRef.current || gestureActiveRef.current) return;
      onMapPickRef.current({ lat: ev.latlng.lat, lon: ev.latlng.lng });
    });

    mapRef.current = map;

    return () => {
      if (gestureCooldownRef.current !== null) {
        window.clearTimeout(gestureCooldownRef.current);
      }
      map.remove();
      mapRef.current = null;
      markerARef.current = null;
      markerBRef.current = null;
      routeLayerGroupRef.current = null;
      tileLayerRef.current = null;
    };
  }, []);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    el.style.cursor = pickingTarget ? 'crosshair' : '';
  }, [pickingTarget]);

  // Sync Marker A (markerSyncVersion snaps rejected drag straight back to confirmed coords)
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    if (!origin) {
      if (markerARef.current) {
        markerARef.current.remove();
        markerARef.current = null;
      }
      return;
    }

    const pos: L.LatLngExpression = [origin.coords.lat, origin.coords.lon];
    if (!markerARef.current) {
      const m = L.marker(pos, {
        draggable: true,
        icon: createPinIcon('A', origin.coords),
        title: `Điểm đi A: ${origin.label}`,
        zIndexOffset: 500,
      }).addTo(map);
      m.on('dragend', () => {
        const ll = m.getLatLng();
        onPinDragRef.current('A', { lat: ll.lat, lon: ll.lng });
      });
      markerARef.current = m;
    } else {
      markerARef.current.setLatLng(pos);
      markerARef.current.options.title = `Điểm đi A: ${origin.label}`;
      syncPinDataset(markerARef.current, origin.coords);
    }
  }, [origin, markerSyncVersion]);

  // Sync Marker B (markerSyncVersion snaps rejected drag straight back to confirmed coords)
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    if (!destination) {
      if (markerBRef.current) {
        markerBRef.current.remove();
        markerBRef.current = null;
      }
      return;
    }

    const pos: L.LatLngExpression = [destination.coords.lat, destination.coords.lon];
    if (!markerBRef.current) {
      const m = L.marker(pos, {
        draggable: true,
        icon: createPinIcon('B', destination.coords),
        title: `Điểm đến B: ${destination.label}`,
        zIndexOffset: 490,
      }).addTo(map);
      m.on('dragend', () => {
        const ll = m.getLatLng();
        onPinDragRef.current('B', { lat: ll.lat, lon: ll.lng });
      });
      markerBRef.current = m;
    } else {
      markerBRef.current.setLatLng(pos);
      markerBRef.current.options.title = `Điểm đến B: ${destination.label}`;
      syncPinDataset(markerBRef.current, destination.coords);
    }
  }, [destination, markerSyncVersion]);

  // Sync route polylines (active royal blue casing, inactive muted dashed - no fake red/green traffic)
  useEffect(() => {
    const group = routeLayerGroupRef.current;
    if (!group) return;
    group.clearLayers();

    if (routes.length === 0) return;

    const ordered = [...routes].sort((a, b) =>
      a.route_id === activeRouteId ? 1 : b.route_id === activeRouteId ? -1 : 0,
    );

    for (const route of ordered) {
      let latLngs: [number, number][];
      try {
        latLngs = geoJsonLineToLatLngs(route.coordinates);
      } catch {
        continue;
      }
      const isActive = route.route_id === activeRouteId;
      if (isActive) {
        L.polyline(latLngs, {
          color: '#FFFFFF',
          weight: 10,
          opacity: 0.95,
          lineJoin: 'round',
          lineCap: 'round',
          interactive: false,
        }).addTo(group);
        L.polyline(latLngs, {
          color: '#1565D8',
          weight: 6,
          opacity: 0.96,
          lineJoin: 'round',
          lineCap: 'round',
        }).addTo(group);
      } else {
        const altLine = L.polyline(latLngs, {
          color: '#6E88A6',
          weight: 5,
          opacity: 0.78,
          dashArray: '8 8',
          lineJoin: 'round',
          lineCap: 'round',
        }).addTo(group);
        altLine.on('click', () => {
          onSelectRouteRef.current(route.route_id);
        });
      }
    }
  }, [routes, activeRouteId]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    const points: [number, number][] = [];
    for (const route of routes) {
      try {
        points.push(...geoJsonLineToLatLngs(route.coordinates));
      } catch {
        // Ignore invalid geometry
      }
    }
    if (points.length === 0) {
      if (origin) points.push([origin.coords.lat, origin.coords.lon]);
      if (destination) points.push([destination.coords.lat, destination.coords.lon]);
    }
    if (points.length === 0) return;

    const bounds = L.latLngBounds(points);
    const isDesktop = window.matchMedia('(min-width: 960px)').matches;
    if (points.length === 1) {
      // Leaflet ignores fitBounds during an animated zoom. A fast second
      // pick or swap must immediately replace this single-point view.
      map.setView(points[0], Math.max(map.getZoom(), 14), { animate: false });
      return;
    }

    // Fit between the actual controls. The full A/B editor is taller than the
    // compact result bar, and the sheet may still be animating to its target.
    const dock = document.querySelector('.top-dock')?.getBoundingClientRect().bottom ?? 60;
    const sheet = document.querySelector<HTMLElement>('.sheet-container');
    const target = Number.parseFloat(sheet?.style.height ?? '') || 196;
    const topPx = Math.max(122, dock) + 24; // also reserve the tile retry banner
    const sheetPx = Math.min(target, Math.max(0, window.innerHeight - topPx - 110));
    map.fitBounds(bounds, {
      paddingTopLeft: isDesktop ? [420, 64] : [48, topPx],
      paddingBottomRight: isDesktop ? [64, 64] : [48, sheetPx + 42],
      maxZoom: 16,
      animate: false,
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fitSignal]);

  const handleReloadTiles = () => {
    if (mapRef.current) {
      mountTileLayer(mapRef.current);
    }
  };

  const canFit = Boolean(origin || destination || routes.length > 0);

  return (
    <div className="map-layer" aria-label="Bản đồ khu vực TP.HCM">
      <div ref={containerRef} className="leaflet-map-host" />

      {tilesFailed && (
        <div className="map-tile-notice" role="alert">
          <WifiOff size={16} aria-hidden="true" />
          <span>Nền bản đồ chưa tải được</span>
          <button type="button" className="map-tile-reload" onClick={handleReloadTiles}>
            <RefreshCw size={13} aria-hidden="true" style={{ marginRight: 4, verticalAlign: 'middle' }} />
            Tải lại bản đồ
          </button>
        </div>
      )}

      {canFit && (
        <button
          type="button"
          className="map-fab-fit"
          onClick={onFitRoute}
          aria-label="Thu trọn tuyến trên bản đồ"
          title="Thu trọn tuyến"
        >
          <LocateFixed size={20} aria-hidden="true" />
        </button>
      )}
    </div>
  );
}
