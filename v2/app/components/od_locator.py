"""Compact offline geographic OD-cell locator (no route lines, no invented names)."""

from __future__ import annotations

from html import escape
from typing import Any

import altair as alt
import pandas as pd
import streamlit as st

from utils.constants import CELL_HEIGHT_M, CELL_WIDTH_M, OD_METADATA, OD_ORDER


def _collect_distinct_cells() -> list[dict[str, object]]:
    """Collect all unique verified OD grid cells across the 4 Porto pairs."""
    seen: set[tuple[int, int]] = set()
    cells: list[dict[str, object]] = []
    for oid in OD_ORDER:
        meta = OD_METADATA[oid]
        for role in ("origin", "destination"):
            grid = tuple(meta[f"{role}_grid"])  # type: ignore[arg-type]
            if grid in seen:
                continue
            seen.add(grid)
            lon_c, lat_c = meta[f"{role}_center"]  # type: ignore[misc]
            lon_lo, lon_hi, lat_lo, lat_hi = meta[f"{role}_bounds"]  # type: ignore[misc]
            cells.append(
                {
                    "grid_key": grid,
                    "lon_c": float(lon_c),
                    "lat_c": float(lat_c),
                    "lon_lo": float(lon_lo),
                    "lon_hi": float(lon_hi),
                    "lat_lo": float(lat_lo),
                    "lat_hi": float(lat_hi),
                }
            )
    return cells


def build_od_locator_chart(od_pair_id: str) -> alt.LayerChart:
    """Build a compact Altair geographic OD-cell plot distinguishing Origin A and Destination B.

    Intentionally draws NO connecting line between A and B so it cannot be mistaken
    for a verified street driving route. Uses a single shared color scale to avoid
    Vega-Lite conflicting-scale warnings.
    """
    meta = OD_METADATA[od_pair_id]
    orig_grid = tuple(meta["origin_grid"])  # type: ignore[arg-type]
    dest_grid = tuple(meta["destination_grid"])  # type: ignore[arg-type]

    rows: list[dict[str, object]] = []
    for cell in _collect_distinct_cells():
        g = cell["grid_key"]
        if g == orig_grid:
            role = "Đi (A)"
            short_tag = "Đi (A)"
        elif g == dest_grid:
            role = "Đến (B)"
            short_tag = "Đến (B)"
        else:
            role = "Ô khác"
            short_tag = ""

        bounds_str = (
            f"Vĩ độ {cell['lat_lo']:.4f}°–{cell['lat_hi']:.4f}°N · "
            f"Kinh độ {abs(float(cell['lon_hi'])):.4f}°–{abs(float(cell['lon_lo'])):.4f}°W"
        )
        rows.append(
            {
                "Vai trò": role,
                "Nhãn": short_tag,
                "Tâm tọa độ": f"{float(cell['lat_c']):.3f}°N, {abs(float(cell['lon_c'])):.3f}°W",
                "Phạm vi ô": bounds_str,
                "Kích thước": f"≈ {CELL_WIDTH_M} m × {CELL_HEIGHT_M} m (0.005° × 0.005°)",
                "lon_c": cell["lon_c"],
                "lat_c": cell["lat_c"],
                "lon_lo": cell["lon_lo"],
                "lon_hi": cell["lon_hi"],
                "lat_lo": cell["lat_lo"],
                "lat_hi": cell["lat_hi"],
            }
        )

    df = pd.DataFrame(rows)
    active_df = df[df["Vai trò"] != "Ô khác"].copy()

    # Zoom cleanly around the selected A & B cells with comfortable margin so cells stay legible.
    min_lon = float(active_df["lon_lo"].min())
    max_lon = float(active_df["lon_hi"].max())
    min_lat = float(active_df["lat_lo"].min())
    max_lat = float(active_df["lat_hi"].max())
    lon_pad = max((max_lon - min_lon) * 0.35, 0.014)
    lat_pad = max((max_lat - min_lat) * 0.35, 0.011)
    x_domain = [min_lon - lon_pad, max_lon + lon_pad]
    y_domain = [min_lat - lat_pad, max_lat + lat_pad]

    # Single shared color scale across all layers -> zero Vega-Lite scale/legend warnings.
    # Legend is omitted inside the narrow canvas because Origin A (blue) and Destination B (teal)
    # badges are already displayed explicitly right beside/above the plot (prevents 390px collapse).
    role_scale = alt.Scale(
        domain=["Đi (A)", "Đến (B)", "Ô khác"],
        range=["#3b82f6", "#0d9488", "#94a3b8"],
    )
    shared_color = alt.Color("Vai trò:N", scale=role_scale, legend=None)

    tooltip_fields = [
        alt.Tooltip("Vai trò:N", title="Vai trò"),
        alt.Tooltip("Tâm tọa độ:N", title="Tâm ô vùng"),
        alt.Tooltip("Phạm vi ô:N", title="Ranh giới ô (WGS84)"),
        alt.Tooltip("Kích thước:N", title="Diện tích xấp xỉ"),
    ]

    # Actual geographic bounding boxes (0.005 deg x 0.005 deg).
    cell_rects = (
        alt.Chart(df)
        .mark_rect(fillOpacity=0.32, strokeWidth=2)
        .encode(
            x=alt.X(
                "lon_lo:Q",
                title="Kinh độ (°E)",
                scale=alt.Scale(domain=x_domain),
                axis=alt.Axis(
                    format=".3f",
                    tickCount=4,
                    labelFontSize=11,
                    titleFontSize=11,
                    gridOpacity=0.22,
                ),
            ),
            x2="lon_hi:Q",
            y=alt.Y(
                "lat_lo:Q",
                title="Vĩ độ (°N)",
                scale=alt.Scale(domain=y_domain),
                axis=alt.Axis(
                    format=".3f",
                    tickCount=4,
                    labelFontSize=11,
                    titleFontSize=11,
                    gridOpacity=0.22,
                ),
            ),
            y2="lat_hi:Q",
            color=shared_color,
            tooltip=tooltip_fields,
        )
    )

    # Clear square region markers at A & B centers so even on the 11.4 km OD_MAIN span they stand out.
    active_markers = (
        alt.Chart(active_df)
        .mark_square(size=220, filled=True, stroke="#ffffff", strokeWidth=1.5)
        .encode(
            x=alt.X("lon_c:Q", scale=alt.Scale(domain=x_domain)),
            y=alt.Y("lat_c:Q", scale=alt.Scale(domain=y_domain)),
            color=shared_color,
            tooltip=tooltip_fields,
        )
    )

    active_labels = (
        alt.Chart(active_df)
        .mark_text(dy=-15, fontSize=12, fontWeight="bold")
        .encode(
            x=alt.X("lon_c:Q", scale=alt.Scale(domain=x_domain)),
            y=alt.Y("lat_c:Q", scale=alt.Scale(domain=y_domain)),
            text=alt.Text("Nhãn:N"),
            color=shared_color,
        )
    )

    return (
        (cell_rects + active_markers + active_labels)
        .properties(height=230, padding={"left": 6, "right": 10, "top": 12, "bottom": 6})
        .configure_view(strokeWidth=0)
    )


def render_od_locator(od_pair_id: str) -> None:
    """Render a compact geographic locator distinguishing Origin A and Destination B."""
    meta = OD_METADATA[od_pair_id]
    dist_km = float(meta["straight_distance_km"])
    orig_label = str(meta["origin_label"])
    dest_label = str(meta["destination_label"])
    direction = str(meta["direction_vi"])

    with st.expander("Xem vị trí hai ô vùng địa lý (Vùng đi A và Vùng đến B)", expanded=True):
        col_info, col_map = st.columns([1.05, 1.45], gap="medium")
        with col_info:
            st.markdown(
                f"""
                <div class="porto-locator-meta">
                    <div class="porto-locator-item">
                        <span class="porto-dot porto-dot-origin"></span>
                        <div>
                            <strong>Vùng đi (A):</strong><br/>
                            <span>{escape(orig_label)}</span>
                        </div>
                    </div>
                    <div class="porto-locator-item">
                        <span class="porto-dot porto-dot-dest"></span>
                        <div>
                            <strong>Vùng đến (B):</strong><br/>
                            <span>{escape(dest_label)}</span>
                        </div>
                    </div>
                    <div class="porto-locator-footnote">
                        Khoảng cách đường chim bay giữa tâm hai ô: <strong>≈ {dist_km:.1f} km</strong>
                        ({escape(direction)}). Mỗi ô đại diện cho một <strong>khu vực rộng khoảng
                        {CELL_WIDTH_M} m × {CELL_HEIGHT_M} m</strong> (0.005° × 0.005°),
                        không phải một địa chỉ cố định và sơ đồ không vẽ tuyến đường lái xe thực tế.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with col_map:
            chart = build_od_locator_chart(od_pair_id)
            st.altair_chart(chart, width="stretch")
