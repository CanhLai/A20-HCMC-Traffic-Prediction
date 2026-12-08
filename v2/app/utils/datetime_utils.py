"""Europe/Lisbon timezone, DST validation, and Vietnamese formatting helpers."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timezone
from decimal import Decimal, ROUND_HALF_UP
from zoneinfo import ZoneInfo

from .constants import (
    HISTORICAL_DATA_START,
    HISTORICAL_ERA_YEAR_MAX,
    HISTORICAL_ERA_YEAR_MIN,
    HISTORICAL_EVAL_START,
    LAST_OBSERVED_DEPARTURE_UTC,
    LISBON_TZ_NAME,
    TEST_SPLIT_END_EXCLUSIVE_UTC,
)

LISBON = ZoneInfo(LISBON_TZ_NAME)

_WEEKDAYS_VI = (
    "Thứ Hai",
    "Thứ Ba",
    "Thứ Tư",
    "Thứ Năm",
    "Thứ Sáu",
    "Thứ Bảy",
    "Chủ Nhật",
)


@dataclass(frozen=True)
class LisbonDateTimeStatus:
    """Validation and resolution result for a Europe/Lisbon local wall clock time."""

    is_valid: bool
    is_nonexistent: bool
    is_ambiguous: bool
    resolved_dt: datetime | None
    offset_label: str
    fold_options: tuple[tuple[int, str, str], ...] = ()
    error_message: str | None = None


def format_offset_label(dt: datetime) -> str:
    """Format a timezone-aware Lisbon datetime's offset, e.g. 'WEST (UTC+01:00)'."""
    offset = dt.utcoffset()
    if offset is None:
        return "Không rõ múi giờ"
    total_minutes = int(offset.total_seconds() // 60)
    sign = "+" if total_minutes >= 0 else "-"
    abs_min = abs(total_minutes)
    hh, mm = divmod(abs_min, 60)
    tz_abbr = dt.tzname() or "Lisbon"
    return f"{tz_abbr} (UTC{sign}{hh:02d}:{mm:02d})"


def format_offset_short(dt: datetime) -> str:
    """Return short offset such as 'UTC+01:00' or 'UTC+00:00'."""
    offset = dt.utcoffset()
    if offset is None:
        return ""
    total_minutes = int(offset.total_seconds() // 60)
    sign = "+" if total_minutes >= 0 else "-"
    abs_min = abs(total_minutes)
    hh, mm = divmod(abs_min, 60)
    return f"UTC{sign}{hh:02d}:{mm:02d}"


def inspect_lisbon_wall_time(
    local_date: date | None,
    local_time: time | None,
    fold: int = 0,
) -> LisbonDateTimeStatus:
    """Inspect a local date + time in Europe/Lisbon and detect DST gaps/overlaps.

    Never assumes the user's host timezone (e.g. Asia/Ho_Chi_Minh).
    """
    if not isinstance(local_date, date) or isinstance(local_date, datetime):
        return LisbonDateTimeStatus(
            is_valid=False,
            is_nonexistent=False,
            is_ambiguous=False,
            resolved_dt=None,
            offset_label="",
            error_message="Vui lòng chọn ngày khởi hành hợp lệ theo giờ Porto (Europe/Lisbon).",
        )
    if not isinstance(local_time, time):
        return LisbonDateTimeStatus(
            is_valid=False,
            is_nonexistent=False,
            is_ambiguous=False,
            resolved_dt=None,
            offset_label="",
            error_message="Vui lòng chọn giờ khởi hành hợp lệ theo giờ Porto (Europe/Lisbon).",
        )
    if type(fold) is not int or fold not in (0, 1):
        return LisbonDateTimeStatus(
            is_valid=False,
            is_nonexistent=False,
            is_ambiguous=False,
            resolved_dt=None,
            offset_label="",
            error_message="Lựa chọn khung giờ DST (fold) không hợp lệ; chỉ chấp nhận 0 hoặc 1.",
        )

    dt0 = datetime(
        local_date.year,
        local_date.month,
        local_date.day,
        local_time.hour,
        local_time.minute,
        local_time.second,
        tzinfo=LISBON,
        fold=0,
    )
    rt0 = dt0.astimezone(timezone.utc).astimezone(LISBON)
    is_nonexistent = (
        rt0.replace(tzinfo=None) != dt0.replace(tzinfo=None)
        or rt0.utcoffset() != dt0.utcoffset()
    )
    if is_nonexistent:
        return LisbonDateTimeStatus(
            is_valid=False,
            is_nonexistent=True,
            is_ambiguous=False,
            resolved_dt=None,
            offset_label="",
            error_message=(
                f"Thời điểm {local_date.strftime('%d/%m/%Y')} lúc "
                f"{local_time.strftime('%H:%M')} không tồn tại theo giờ địa phương Porto "
                "(Europe/Lisbon) do bước nhảy chuyển sang giờ mùa hè (DST: đồng hồ nhảy từ "
                "00:59 sang 02:00). Vui lòng chọn giờ trước 01:00 hoặc từ 02:00 trở đi."
            ),
        )

    dt1 = dt0.replace(fold=1)
    is_ambiguous = dt0.utcoffset() != dt1.utcoffset()
    chosen = dt1 if (is_ambiguous and fold == 1) else dt0

    fold_options: tuple[tuple[int, str, str], ...] = ()
    if is_ambiguous:
        fold_options = (
            (
                0,
                f"Lần 1 — trước khi lùi giờ ({format_offset_label(dt0)})",
                dt0.isoformat(),
            ),
            (
                1,
                f"Lần 2 — sau khi lùi giờ ({format_offset_label(dt1)})",
                dt1.isoformat(),
            ),
        )

    return LisbonDateTimeStatus(
        is_valid=True,
        is_nonexistent=False,
        is_ambiguous=is_ambiguous,
        resolved_dt=chosen,
        offset_label=format_offset_label(chosen),
        fold_options=fold_options,
        error_message=None,
    )


def parse_custom_time_list(raw_text: str) -> tuple[list[time], list[str]]:
    """Parse comma/semicolon/newline-separated HH:MM time tokens safely."""
    if not raw_text or not raw_text.strip():
        return [], []

    normalized = raw_text.replace(";", ",").replace("\n", ",")
    parsed: list[time] = []
    errors: list[str] = []
    for token in normalized.split(","):
        cleaned = token.strip()
        if not cleaned:
            continue
        parts = cleaned.split(":")
        if len(parts) != 2 or not all(p.isdigit() for p in parts):
            errors.append(
                f"Định dạng giờ '{cleaned}' không hợp lệ (cần dạng HH:MM, ví dụ 09:00 hoặc 15:30)."
            )
            continue
        hour, minute = int(parts[0]), int(parts[1])
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            errors.append(
                f"Giờ '{cleaned}' nằm ngoài phạm vi 00:00–23:59."
            )
            continue
        parsed.append(time(hour, minute))
    return parsed, errors


def classify_date_period(local_dt: datetime) -> str:
    """Classify a Lisbon-local datetime relative to actual observations and split boundaries.

    Distinguishes:
    - historical_eval_window: 2014-03-17 00:00+00:00 through last actual observed trip
      (2014-07-01 00:37:48+01:00 / 2014-06-30 23:37:48Z).
    - historical_test_gap_no_observations: strictly after last actual observation
      up to the contractual test-window end (2014-07-07 00:00+01:00), where no trips exist.
    - historical_train_window: 2013-07-01 through 2014-03-16.
    - historical_year_post_dataset: remainder of 2014 on/after 2014-07-07.
    - outside_historical_era: outside calendar years 2013-2014.
    """
    lisbon_dt = local_dt.astimezone(LISBON)
    utc_dt = local_dt.astimezone(timezone.utc)
    eval_start_utc = datetime(
        HISTORICAL_EVAL_START.year,
        HISTORICAL_EVAL_START.month,
        HISTORICAL_EVAL_START.day,
        0,
        0,
        0,
        tzinfo=LISBON,
    ).astimezone(timezone.utc)

    if eval_start_utc <= utc_dt <= LAST_OBSERVED_DEPARTURE_UTC:
        return "historical_eval_window"
    if LAST_OBSERVED_DEPARTURE_UTC < utc_dt < TEST_SPLIT_END_EXCLUSIVE_UTC:
        return "historical_test_gap_no_observations"
    if HISTORICAL_DATA_START <= lisbon_dt.date() < HISTORICAL_EVAL_START:
        return "historical_train_window"
    if HISTORICAL_ERA_YEAR_MIN <= lisbon_dt.year <= HISTORICAL_ERA_YEAR_MAX:
        return "historical_year_post_dataset"
    return "outside_historical_era"


def weekday_name_vi(dt: datetime) -> str:
    """Return Vietnamese weekday name for a Lisbon-local datetime."""
    return _WEEKDAYS_VI[dt.astimezone(LISBON).weekday()]


def format_lisbon_datetime(iso_or_dt: str | datetime, include_seconds: bool | None = None) -> str:
    """Format an ISO string or datetime in Europe/Lisbon for Vietnamese UI display."""
    dt = (
        datetime.fromisoformat(iso_or_dt.replace("Z", "+00:00"))
        if isinstance(iso_or_dt, str)
        else iso_or_dt
    ).astimezone(LISBON)
    show_sec = dt.second != 0 if include_seconds is None else include_seconds
    time_fmt = "%H:%M:%S" if show_sec else "%H:%M"
    return f"{dt.strftime('%d/%m/%Y')} {dt.strftime(time_fmt)} ({format_offset_short(dt)})"


def format_lisbon_time_short(
    iso_or_dt: str | datetime,
    include_offset: bool = False,
    include_seconds: bool | None = None,
) -> str:
    """Format short Lisbon clock time such as '08:00' or '08:21:15'."""
    dt = (
        datetime.fromisoformat(iso_or_dt.replace("Z", "+00:00"))
        if isinstance(iso_or_dt, str)
        else iso_or_dt
    ).astimezone(LISBON)
    show_sec = dt.second != 0 if include_seconds is None else include_seconds
    time_str = dt.strftime("%H:%M:%S" if show_sec else "%H:%M")
    if include_offset:
        return f"{time_str} ({format_offset_short(dt)})"
    return time_str


def format_utc_datetime(iso_or_dt: str | datetime) -> str:
    """Format an ISO string or datetime on the UTC timeline."""
    dt = (
        datetime.fromisoformat(iso_or_dt.replace("Z", "+00:00"))
        if isinstance(iso_or_dt, str)
        else iso_or_dt
    ).astimezone(timezone.utc)
    return dt.strftime("%d/%m/%Y %H:%M:%S UTC")


def round_minutes_display(minutes: float) -> float:
    """Round minutes to 2 decimals with ROUND_HALF_UP for consistent Python/Altair display."""
    quantized = Decimal(str(minutes)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return float(quantized)


def format_minutes_number(minutes: float) -> str:
    """Format minutes as a 2-decimal number using ROUND_HALF_UP (e.g. '20.13')."""
    quantized = Decimal(str(minutes)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{quantized:.2f}"


def format_minutes_vi(minutes: float) -> str:
    """Format travel duration in minutes cleanly and consistently with charts."""
    return f"{format_minutes_number(minutes)} phút"


def format_minutes_detail_vi(minutes: float) -> str:
    """Format minutes as 'X phút Y giây' for intuitive human reading."""
    total_seconds = int(round(minutes * 60))
    mins, secs = divmod(abs(total_seconds), 60)
    sign = "-" if total_seconds < 0 else ""
    if secs == 0:
        return f"{sign}{mins} phút"
    return f"{sign}{mins} phút {secs:02d} giây"


def format_delta_minutes_vi(delta_min: float, is_reference: bool = False) -> str:
    """Format duration difference relative to the reference slot."""
    if is_reference:
        return "0.00 phút (mốc)"
    if abs(delta_min) < 1e-9:
        return "0.00 phút (bằng mốc)"
    sign = "+" if delta_min > 0 else ""
    return f"{sign}{format_minutes_number(delta_min)} phút"


def format_two_hour_bin(start_hour: int) -> str:
    """Format a two-hour local bin start hour, e.g. 8 -> '08:00–09:59'."""
    end_hour = (start_hour + 1) % 24
    return f"{start_hour:02d}:00–{end_hour:02d}:59"
