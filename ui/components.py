"""Shared, escaped presentation components for seller and admin screens."""

from html import escape
import re

import streamlit as st


def render_page_header(title: str, description: str, action_label: str = "", action_help: str = "") -> None:
    action_html = ""
    if action_label:
        action_html = f'<div class="page-header-actions"><span class="badge-neu" title="{escape(str(action_help), quote=True)}">{escape(str(action_label))}</span></div>'
    st.markdown(
        f'<div class="page-header">'
        f'  <div>'
        f'    <h1 class="page-header-title">{escape(str(title))}</h1>'
        f'    <p class="page-header-desc">{escape(str(description))}</p>'
        f'  </div>'
        f'  {action_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def clamp_typed_page(key: str, pages: int) -> None:
    """Callback for a typed page number: open the nearest page that exists and say so."""
    typed = st.session_state.get(key)
    page = min(max(1, int(typed or 1)), pages)
    if page != typed:
        st.session_state[key] = page
        last = f"{pages:,}".replace(",", ".")
        st.toast(f"Danh sách có {last} trang. Đang mở trang {page:,}.".replace(",", "."))


def render_kpi(
    label: str,
    value: str,
    icon: str = "",
    delta: str = "",
    delta_type: str = "neutral",
    tooltip: str = "",
) -> None:
    # Retain the legacy argument for callers; the application uses text only.
    tooltip_attr = f'title="{escape(str(tooltip), quote=True)}"' if tooltip else ""
    delta_html = ""
    if delta:
        true_delta = bool(re.match(r"^[+−-]\s*\d", str(delta)))
        tone = delta_type if true_delta and delta_type in {"good", "bad"} else "neutral"
        delta_html = f'<span class="kpi-delta-{tone}">{escape(str(delta))}</span>'
    st.markdown(
        f'<div class="kpi-card" {tooltip_attr}>'
        f'  <div class="kpi-header"><span class="kpi-label">{escape(str(label))}</span></div>'
        f'  <div class="kpi-value">{escape(str(value))}</div>'
        f'  <div class="kpi-footer">{delta_html}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
