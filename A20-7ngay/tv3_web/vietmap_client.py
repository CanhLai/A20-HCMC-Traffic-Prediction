
"""Client for VIETMAP Route API v4."""

import os
from pathlib import Path

import requests
from dotenv import load_dotenv

BASE_URL = "https://maps.vietmap.vn/api/route/v4"

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


class VietmapError(Exception):
    """Raised when VIETMAP routing fails."""


def get_route(origin, destination, vehicle="motorcycle"):
    """Request a route between two (latitude, longitude) points."""

    api_key = os.getenv("VIETMAP_API_KEY")
    if not api_key:
        raise VietmapError("Missing VIETMAP_API_KEY in .env")

    if vehicle not in ("motorcycle", "car"):
        raise VietmapError("Vehicle must be motorcycle or car")

    for point in (origin, destination):
        if len(point) != 2:
            raise VietmapError("Coordinates must contain latitude and longitude")
        lat, lon = point
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise VietmapError("Invalid coordinates")

    params = [
        ("apikey", api_key),
        ("point", f"{origin[0]},{origin[1]}"),
        ("point", f"{destination[0]},{destination[1]}"),
        ("points_encoded", "false"),
        ("vehicle", vehicle),
        ("alternative", "false"),
    ]

    try:
        response = requests.get(
            BASE_URL,
            params=params,
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()

    except requests.exceptions.HTTPError as exc:
        status = response.status_code
        raise VietmapError(f"VIETMAP HTTP error: {status}") from exc

    except requests.exceptions.RequestException as exc:
        raise VietmapError(f"Connection error: {exc}") from exc

    except ValueError as exc:
        raise VietmapError("Invalid JSON response") from exc

    if data.get("code") != "OK" or not data.get("paths"):
        raise VietmapError("No valid route returned by VIETMAP")

    return data
