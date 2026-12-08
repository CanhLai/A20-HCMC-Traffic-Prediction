"""Header banner and light/dark theme-adaptive styling for Porto ETA Planner."""

from __future__ import annotations

import streamlit as st

from utils.constants import APP_SUBTITLE, APP_TITLE


def inject_styles() -> None:
    """Apply clean, accessible styling that adapts smoothly to Streamlit Light & Dark themes."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2.8rem;
            max-width: 1120px;
        }
        /* Header banner: rich deep-slate surface with guaranteed white text contrast in both themes */
        .porto-header {
            background: linear-gradient(135deg, #0d2b45 0%, #164863 100%);
            color: #f8fafc;
            padding: 1.25rem 1.55rem;
            border-radius: 14px;
            margin-bottom: 0.85rem;
            border: 1px solid rgba(255, 255, 255, 0.14);
            box-shadow: 0 4px 16px rgba(13, 43, 69, 0.14);
        }
        .porto-header h1 {
            color: #ffffff;
            margin: 0 0 0.25rem 0;
            font-size: 1.8rem;
            font-weight: 700;
            letter-spacing: -0.015em;
            line-height: 1.2;
        }
        .porto-subtitle {
            color: #dbeafe;
            margin: 0 0 0.7rem 0;
            font-size: 0.98rem;
            line-height: 1.45;
        }
        .porto-badges {
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
        }
        .porto-badge {
            display: inline-block;
            background: rgba(255, 255, 255, 0.14);
            color: #f8fafc;
            border: 1px solid rgba(255, 255, 255, 0.28);
            border-radius: 999px;
            padding: 0.2rem 0.72rem;
            font-size: 0.81rem;
            font-weight: 600;
        }

        /* Compact active-trip summary strip (always visible on mobile & desktop) */
        .porto-trip-strip {
            background: var(--secondary-background-color);
            border: 1px solid rgba(128, 142, 160, 0.28);
            border-radius: 10px;
            padding: 0.65rem 0.9rem;
            color: var(--text-color);
            font-size: 0.9rem;
            line-height: 1.4;
        }
        .porto-trip-strip-stale {
            border-color: rgba(217, 119, 6, 0.55);
            border-left: 4px solid #d97706;
        }
        .porto-trip-strip-label {
            font-size: 0.76rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.03em;
            opacity: 0.72;
            margin-bottom: 0.15rem;
        }

        /* Theme-adaptive section heading */
        .porto-section-title {
            font-size: 1.2rem;
            font-weight: 700;
            color: var(--text-color);
            margin: 0.35rem 0 0.2rem 0;
            letter-spacing: -0.01em;
        }
        .porto-section-sub {
            font-size: 0.93rem;
            color: var(--text-color);
            opacity: 0.78;
            margin: 0 0 0.9rem 0;
            line-height: 1.45;
        }

        /* Primary Hero ETA Cards (theme-adaptive via Streamlit CSS variables) */
        .porto-hero-card {
            background: var(--secondary-background-color);
            border: 1px solid rgba(128, 142, 160, 0.28);
            border-top: 4px solid #0d9488;
            border-radius: 14px;
            padding: 1.2rem 1.35rem;
            color: var(--text-color);
            height: 100%;
        }
        .porto-hero-card-blue {
            border-top-color: #3b82f6;
        }
        .porto-hero-card-amber {
            border-top-color: #d97706;
        }
        .porto-hero-card-stale {
            opacity: 0.82;
            border-style: dashed;
        }
        .porto-hero-label {
            font-size: 0.81rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: var(--text-color);
            opacity: 0.72;
            margin-bottom: 0.35rem;
        }
        .porto-hero-value {
            font-size: 2.3rem;
            font-weight: 800;
            color: var(--text-color);
            line-height: 1.15;
            letter-spacing: -0.02em;
            margin-bottom: 0.35rem;
        }
        .porto-hero-sub {
            font-size: 0.94rem;
            color: var(--text-color);
            opacity: 0.84;
            line-height: 1.4;
        }

        /* Plain-Vietnamese summary callout */
        .porto-explain-box {
            background: var(--secondary-background-color);
            border: 1px solid rgba(128, 142, 160, 0.25);
            border-left: 4px solid #3b82f6;
            border-radius: 10px;
            padding: 0.9rem 1.1rem;
            margin-top: 0.85rem;
            margin-bottom: 0.85rem;
            color: var(--text-color);
            font-size: 0.95rem;
            line-height: 1.55;
        }

        /* Geographic OD-cell locator details */
        .porto-locator-meta {
            display: flex;
            flex-direction: column;
            gap: 0.65rem;
            color: var(--text-color);
            font-size: 0.92rem;
            line-height: 1.45;
        }
        .porto-locator-item {
            display: flex;
            align-items: flex-start;
            gap: 0.55rem;
            background: var(--secondary-background-color);
            border: 1px solid rgba(128, 142, 160, 0.22);
            border-radius: 10px;
            padding: 0.65rem 0.8rem;
        }
        .porto-dot {
            width: 12px;
            height: 12px;
            border-radius: 3px;
            margin-top: 0.28rem;
            flex-shrink: 0;
        }
        .porto-dot-origin {
            background: #3b82f6;
        }
        .porto-dot-dest {
            background: #0d9488;
        }
        .porto-locator-footnote {
            font-size: 0.85rem;
            opacity: 0.82;
            line-height: 1.45;
        }

        /* Compact objective cards in comparison view */
        .porto-obj-card {
            background: var(--secondary-background-color);
            border: 1px solid rgba(128, 142, 160, 0.28);
            border-left: 4px solid #0d9488;
            border-radius: 12px;
            padding: 0.95rem 1.1rem;
            color: var(--text-color);
            height: 100%;
        }
        .porto-obj-card-blue {
            border-left-color: #3b82f6;
        }
        .porto-obj-label {
            font-size: 0.79rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.03em;
            color: var(--text-color);
            opacity: 0.72;
            margin-bottom: 0.25rem;
        }
        .porto-obj-value {
            font-size: 1.24rem;
            font-weight: 700;
            color: var(--text-color);
            line-height: 1.3;
            margin-bottom: 0.25rem;
        }
        .porto-obj-sub {
            font-size: 0.89rem;
            color: var(--text-color);
            opacity: 0.82;
            line-height: 1.45;
        }

        /* Subtle non-recommendation note */
        .porto-note-strip {
            background: var(--secondary-background-color);
            border: 1px solid rgba(217, 119, 6, 0.38);
            border-left: 4px solid #d97706;
            border-radius: 10px;
            padding: 0.78rem 1rem;
            margin-top: 0.85rem;
            color: var(--text-color);
            font-size: 0.9rem;
            line-height: 1.5;
        }

        @media (max-width: 768px) {
            .block-container {
                padding-top: 1rem;
                padding-left: 0.9rem;
                padding-right: 0.9rem;
            }
            .porto-header {
                padding: 1rem 1.1rem;
            }
            .porto-header h1 {
                font-size: 1.4rem;
            }
            .porto-hero-value {
                font-size: 1.85rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header() -> None:
    """Render a clean, scannable header banner without redundant duplicated warnings."""
    st.markdown(
        f"""
        <div class="porto-header">
            <h1>{APP_TITLE}</h1>
            <p class="porto-subtitle">{APP_SUBTITLE}</p>
            <div class="porto-badges">
                <span class="porto-badge">Porto, Bồ Đào Nha</span>
                <span class="porto-badge">Quan sát taxi 07/2013 – 01/07/2014</span>
                <span class="porto-badge">Ô vùng địa lý đi – đến (không phải tuyến phố)</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
