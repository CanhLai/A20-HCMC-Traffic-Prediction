"""Client for VIETMAP Route API v4 with offline-safe env loading and secret redaction."""

from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any

import requests

BASE_URL = "https://maps.vietmap.vn/api/route/v4"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
MIN_POINT_DISTANCE_M = 30.0
EARTH_RADIUS_M = 6_371_000.0
VALID_VEHICLES = ("motorcycle", "car")

_ENV_LOADED = False


def _load_dotenv_safe(env_path: Path) -> None:
    """Load simple KEY=VALUE lines from .env without overriding existing env vars or printing secrets."""
    global _ENV_LOADED
    if _ENV_LOADED:
        return
    _ENV_LOADED = True
    try:
        from dotenv import load_dotenv  # type: ignore[import-not-found]
    except ImportError:
        pass
    else:
        load_dotenv(env_path, override=False)
        return

    if not env_path.is_file():
        return
    try:
        raw_text = env_path.read_text(encoding="utf-8-sig")
    except OSError:
        return
    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key or not key.replace("_", "").isalnum():
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        os.environ.setdefault(key, value)


_load_dotenv_safe(PROJECT_ROOT / ".env")


class VietmapError(Exception):
    """Raised when VIETMAP routing fails without leaking credentials or request URLs."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "UPSTREAM_ERROR",
        http_status: int | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.http_status = http_status


def is_vietmap_configured() -> bool:
    """Return True if VIETMAP_API_KEY is present in the environment without exposing it."""
    _load_dotenv_safe(PROJECT_ROOT / ".env")
    return bool(os.getenv("VIETMAP_API_KEY", "").strip())


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(max(0.0, h))))


def _validate_point(point: Any, label: str) -> tuple[float, float]:
    if not isinstance(point, (tuple, list)) or len(point) != 2:
        raise VietmapError(f"Point {label} must contain (latitude, longitude)", code="INVALID_INPUT")
    raw_lat, raw_lon = point
    if isinstance(raw_lat, bool) or isinstance(raw_lon, bool):
        raise VietmapError(f"Point {label} coordinates must not be boolean", code="INVALID_INPUT")
    if not isinstance(raw_lat, (int, float)) or not isinstance(raw_lon, (int, float)):
        raise VietmapError(f"Point {label} coordinates must be numeric", code="INVALID_INPUT")
    lat = float(raw_lat)
    lon = float(raw_lon)
    if not (math.isfinite(lat) and math.isfinite(lon)):
        raise VietmapError(f"Point {label} coordinates must be finite", code="INVALID_INPUT")
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        raise VietmapError(f"Point {label} coordinates out of range", code="INVALID_INPUT")
    return lat, lon


def get_route(
    origin: tuple[float, float],
    destination: tuple[float, float],
    vehicle: str = "motorcycle",
    *,
    timeout: float = 15.0,
    alternative: bool = False,
) -> dict[str, Any]:
    """Request a route between two (latitude, longitude) points for the exact vehicle."""
    _load_dotenv_safe(PROJECT_ROOT / ".env")
    api_key = os.getenv("VIETMAP_API_KEY", "").strip()
    if not api_key:
        raise VietmapError(
            "Missing VIETMAP_API_KEY in environment or .env",
            code="MISSING_API_KEY",
        )

    if vehicle not in VALID_VEHICLES:
        raise VietmapError("Vehicle must be motorcycle or car", code="INVALID_INPUT")

    lat1, lon1 = _validate_point(origin, "origin")
    lat2, lon2 = _validate_point(destination, "destination")
    if _haversine_m(lat1, lon1, lat2, lon2) < MIN_POINT_DISTANCE_M:
        raise VietmapError(
            "Origin and destination are identical or too close (< 30 m)",
            code="INVALID_INPUT",
        )

    params = [
        ("apikey", api_key),
        ("point", f"{lat1},{lon1}"),
        ("point", f"{lat2},{lon2}"),
        ("points_encoded", "false"),
        ("vehicle", vehicle),
        ("alternative", "true" if alternative else "false"),
    ]

    try:
        response = requests.get(
            BASE_URL,
            params=params,
            timeout=timeout,
        )
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else None
        if status in (401, 403):
            raise VietmapError(
                f"VIETMAP authentication error: HTTP {status}",
                code="AUTH_ERROR",
                http_status=status,
            ) from None
        if status == 429:
            raise VietmapError(
                "VIETMAP rate limit exceeded: HTTP 429",
                code="RATE_LIMITED",
                http_status=429,
            ) from None
        if status is not None and status >= 500:
            raise VietmapError(
                f"VIETMAP upstream server error: HTTP {status}",
                code="UPSTREAM_ERROR",
                http_status=status,
            ) from None
        raise VietmapError(
            f"VIETMAP HTTP error: HTTP {status}",
            code="UPSTREAM_ERROR",
            http_status=status,
        ) from None
    except requests.exceptions.Timeout:
        raise VietmapError("VIETMAP request timed out", code="TIMEOUT") from None
    except requests.exceptions.RequestException:
        # Never propagate raw exception text because requests URLs can include ?apikey=...
        raise VietmapError("VIETMAP connection error", code="NETWORK_ERROR") from None
    except ValueError:
        raise VietmapError("Invalid JSON response from VIETMAP", code="INVALID_RESPONSE") from None

    if not isinstance(data, dict):
        raise VietmapError("Invalid JSON response from VIETMAP", code="INVALID_RESPONSE")

    paths = data.get("paths")
    if data.get("code") != "OK" or not isinstance(paths, list) or len(paths) == 0:
        raise VietmapError("No valid route returned by VIETMAP", code="NO_ROUTE")

    return data
