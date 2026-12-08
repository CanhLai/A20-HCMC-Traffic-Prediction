"""Porto ETA Planner — Streamlit entry point (NT120 A20 V2).

Run from repository root:
    python -m streamlit run v2/app/app.py
"""

from __future__ import annotations

from pathlib import Path
import sys

import streamlit as st

# Support running via `python -m streamlit run v2/app/app.py` from any working directory.
_APP_DIR = str(Path(__file__).resolve().parent)
if _APP_DIR not in sys.path:
    sys.path.insert(0, _APP_DIR)

from components.comparison_view import render_comparison_section  # noqa: E402
from components.controls import (  # noqa: E402
    render_mobile_trip_bar,
    render_trip_controls,
)
from components.header import inject_styles, render_header  # noqa: E402
from components.methodology_view import render_methodology_and_limitations  # noqa: E402
from components.prediction_view import (  # noqa: E402
    render_prediction_error,
    render_prediction_result,
)
from utils.constants import APP_TITLE  # noqa: E402
from utils.planner_service import (  # noqa: E402
    AppServiceError,
    AppValidationError,
    load_eta_service,
    run_single_prediction,
)

st.set_page_config(
    page_title=f"{APP_TITLE} — Ước lượng thời gian di chuyển lịch sử",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource(show_spinner="Đang tải mô hình dự báo lịch sử...")
def get_cached_eta_service():
    """Load the verified bundled HistoricalMedian inference service once per process."""
    return load_eta_service()


def main() -> None:
    """Execute the Porto ETA Planner Streamlit application flow."""
    inject_styles()
    render_header()

    trip_config = render_trip_controls()
    render_mobile_trip_bar(trip_config)

    try:
        service = get_cached_eta_service()
    except AppServiceError as exc:
        render_prediction_error(exc.user_message, code=exc.code, trip_config=trip_config)
        render_methodology_and_limitations()
        return

    try:
        prediction = run_single_prediction(
            service=service,
            od_pair_id=trip_config.od_pair_id,
            local_date=trip_config.departure_date,
            local_time=trip_config.departure_time,
            horizon_min=trip_config.horizon_min,
            fold=trip_config.fold,
        )
    except (AppValidationError, AppServiceError) as exc:
        render_prediction_error(exc.user_message, code=exc.code, trip_config=trip_config)
        render_methodology_and_limitations()
        return

    render_prediction_result(prediction, trip_config=trip_config)
    comparison = render_comparison_section(
        service=service,
        prediction=prediction,
        departure_date=trip_config.departure_date,
        departure_time=trip_config.departure_time,
        primary_fold=trip_config.fold,
    )
    render_methodology_and_limitations(prediction=prediction, comparison=comparison)


if __name__ == "__main__":
    main()
