"""Background and card styling that the Streamlit theme options cannot express.

Purely cosmetic: the selectors are Streamlit's data-testid attributes, and if a
future Streamlit renames them the app still works with the plain theme.
"""

import streamlit as st

_GLOW = {
    "light": ("rgba(27, 100, 190, 0.20)", "rgba(0, 158, 115, 0.14)"),
    "dark": ("rgba(124, 180, 255, 0.20)", "rgba(0, 158, 115, 0.16)"),
}
# Opaque cards keep text contrast independent of the gradient behind them.
_CARD = {
    "light": ("#ffffff", "0 1px 2px rgba(15, 23, 42, 0.04), 0 6px 20px rgba(15, 23, 42, 0.06)"),
    "dark": ("#141c2f", "0 1px 2px rgba(0, 0, 0, 0.30), 0 6px 20px rgba(0, 0, 0, 0.30)"),
}


def apply_style() -> None:
    """apply_style — soft gradient background, solid cards with a light shadow, tabular KPI digits."""
    mode = "dark" if st.context.theme.type == "dark" else "light"
    glow_a, glow_b = _GLOW[mode]
    card, shadow = _CARD[mode]
    st.html(
        f"""<style>
        [data-testid="stApp"] {{
            background-image:
                radial-gradient(60rem 40rem at 0% -10%, {glow_a}, transparent 60%),
                radial-gradient(50rem 36rem at 100% 0%, {glow_b}, transparent 60%);
            background-attachment: fixed;
        }}
        [data-testid="stHeader"] {{ background: transparent; }}
        [data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]),
        [data-testid="stMetric"] {{
            background: {card};
            box-shadow: {shadow};
        }}
        [data-testid="stMetricValue"] {{ font-variant-numeric: tabular-nums; }}
        </style>"""
    )
