"""
CUSTOMER VOICE AI - SAAS CHART MODULE (Plotly)
Chuẩn thiết kế: Stripe Dashboard, Linear, Metabase
Nền trong suốt, không viền, lưới mờ, tooltip tiếng Việt, bảng màu cảm xúc chuẩn.
"""

from hashlib import sha1
from html import escape
from textwrap import wrap
from typing import Callable, Dict, List, Optional
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

from ui.presentation import format_number


# ==============================================================================
# HỆ THỐNG MÀU CHUẨN CẢM XÚC & THƯƠNG HIỆU
# ==============================================================================
SENTIMENT_COLORS = {
    "Tích cực": "#10b981",    # Xanh lá ngọc (Emerald 500)
    "Trung tính": "#64748b",   # Xám Slate (Slate 500)
    "Chưa rõ cảm xúc": "#64748b",
    "Hỗn hợp": "#f59e0b",     # Vàng cam (Amber 500)
    "Tiêu cực": "#ef4444",     # Đỏ san hô (Red 500)
}

BRAND_PRIMARY = "#2563eb"     # Xanh hoàng gia (Blue 600)
BRAND_SECONDARY = "#0284c7"   # Xanh cyan (Sky 600)
CATEGORY_PALETTE = ["#2563eb", "#0284c7", "#0d9488", "#10b981", "#f59e0b", "#6366f1", "#8b5cf6"]
LABEL_COLOR = "#334155"


def _wrapped_label(value: object, width: int = 18) -> str:
    """Wrap visible axis text while retaining the original category in the trace."""
    lines = wrap(str(value), width=width, break_long_words=True)
    if len(lines) > 3:
        lines = [*lines[:2], lines[2].rstrip() + "…"]
    return "<br>".join(escape(line) for line in lines)


def _horizontal_labels(fig: go.Figure, labels, height: int) -> go.Figure:
    """Reserve readable rows and axis space for product/category names."""
    labels = list(labels)
    wrapped = [_wrapped_label(label) for label in labels]
    row_heights = [max(38, 17 * (label.count("<br>") + 1) + 14) for label in wrapped]
    fig.update_yaxes(tickmode="array", tickvals=labels, ticktext=wrapped, automargin=True)
    fig.update_layout(height=max(height, sum(row_heights) + 100), margin=dict(l=122, r=65))
    return fig


def _count_range(values, padding: float = 1.28) -> list[float]:
    maximum = max((float(value) for value in values), default=0)
    return [0, max(1, maximum * padding)]


def _count_ticks(values) -> dict:
    """Avoid repeated rounded labels such as 1, 1, 2, 2 on tiny samples."""
    if max((float(value) for value in values), default=0) <= 5:
        return {"tickmode": "linear", "tick0": 0, "dtick": 1}
    return {}


def apply_saas_theme(fig: go.Figure, height: int = 300) -> go.Figure:
    """Áp dụng thiết kế chuẩn SaaS tối giản: trong suốt, không viền cứng, lưới xám mờ."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=height,
        separators=",.",
        font=dict(family="Inter, -apple-system, sans-serif", size=14, color=LABEL_COLOR),
        margin=dict(t=28, r=24, l=20, b=42),
        autosize=True,
        hoverlabel=dict(
            bgcolor="#ffffff",
            bordercolor="#e2e8f0",
            font_size=14,
            font_family="Inter, sans-serif",
            font_color="#0f172a",
        ),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.28,
            xanchor="left",
            x=0,
            title_text="",
            font=dict(size=13, color=LABEL_COLOR),
        ),
    )
    fig.update_xaxes(
        showline=False,
        zeroline=False,
        gridcolor="#f1f5f9",
        tickfont=dict(size=13, color="#475569"),
        title_font=dict(size=13, color=LABEL_COLOR),
        separatethousands=True,
        automargin=True,
    )
    fig.update_yaxes(
        showline=False,
        zeroline=False,
        gridcolor="#f1f5f9",
        tickfont=dict(size=13, color="#475569"),
        title_font=dict(size=13, color=LABEL_COLOR),
        separatethousands=True,
        automargin=True,
    )
    return fig


def render_chart_card(title: str, subtitle: str, fig: go.Figure, *, actions: Optional[Callable] = None) -> None:
    """Keep the explanation and the editable Plotly figure in one native card."""
    card_key = "chart_" + sha1(title.encode("utf-8")).hexdigest()[:12]
    with st.container(border=True, key=card_key):
        st.markdown(
            f'<div class="chart-header">'
            f'<div class="chart-title">{escape(title)}</div>'
            f'<div class="chart-subtitle">{escape(subtitle)}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False, "responsive": True})
        if actions is not None:
            actions()


# ==============================================================================
# CÁC HÀM XÂY DỰNG BIỂU ĐỒ NGHIỆP VỤ
# ==============================================================================

def chart_sentiment_distribution(
    summary_df: pd.DataFrame, height: int = 280, *, rating_groups: bool = False
) -> go.Figure:
    """Display rating-derived groups explicitly when the source is star ratings."""
    labels = ["Tiêu cực", "Trung tính", "Tích cực"] if rating_groups else ["Tiêu cực", "Hỗn hợp", "Tích cực"]
    display_labels = ["1–2 sao", "3 sao", "4–5 sao"] if rating_groups else labels
    values = [int(summary_df.loc[lab, "Số lượng đánh giá"]) if lab in summary_df.index else 0 for lab in labels]
    total = sum(values) if sum(values) > 0 else 1
    pcts = [v / total * 100 for v in values]
    colors = [SENTIMENT_COLORS[lab] for lab in labels]

    fig = go.Figure(
        data=[
            go.Bar(
                x=display_labels,
                y=values,
                marker=dict(color=colors, line=dict(width=0)),
                customdata=pcts,
                hovertemplate="<b>%{x}</b><br>Số lượng: %{y:,.0f} đánh giá<br>Tỷ lệ: %{customdata:.1f}%<extra></extra>",
                text=[f"{format_number(v)} ({format_number(p, 1)}%)" if v > 0 else "0" for v, p in zip(values, pcts)],
                texttemplate="%{y:,.0f}<br>(%{customdata:.1f}%)",
                textposition="outside",
                textfont=dict(size=13, color=LABEL_COLOR),
                cliponaxis=False,
            )
        ]
    )
    fig.update_layout(yaxis_title="Số đánh giá", xaxis_title="")
    fig.update_yaxes(tickformat=",.0f", range=_count_range(values), **_count_ticks(values))
    return apply_saas_theme(fig, height=height)


def chart_data_health(status_counts: pd.Series, height: int = 280) -> go.Figure:
    """Biểu đồ kiểm định tiền xử lý và chất lượng dữ liệu."""
    labels = list(status_counts.index)
    values = list(status_counts.values)
    total = sum(values) if sum(values) > 0 else 1
    pcts = [v / total * 100 for v in values]

    fig = go.Figure(
        data=[
            go.Bar(
                y=labels,
                x=values,
                orientation="h",
                marker=dict(color="#0ea5e9", line=dict(width=0)),
                customdata=pcts,
                hovertemplate="<b>%{y}</b><br>Số lượng: %{x:,.0f} dòng<br>Tỷ lệ: %{customdata:.1f}%<extra></extra>",
                text=[f"{format_number(v)} ({format_number(p, 1)}%)" for v, p in zip(values, pcts)],
                textposition="outside",
                textfont=dict(size=13, color=LABEL_COLOR),
                cliponaxis=False,
            )
        ]
    )
    fig.update_layout(xaxis_title="Số dòng dữ liệu", yaxis_title="", yaxis=dict(autorange="reversed"))
    fig.update_xaxes(tickformat=",.0f", range=_count_range(values, 1.5), **_count_ticks(values))
    return _horizontal_labels(apply_saas_theme(fig, height=height), labels, height)


def chart_sentiment_trend(
    trend_df: pd.DataFrame, height: int = 280, *, rating_groups: bool = False
) -> go.Figure:
    """Display the source of the three groups in both legend and tooltip."""
    fig = go.Figure()
    rating_labels = {"Tiêu cực": "1–2 sao", "Trung tính": "3 sao", "Tích cực": "4–5 sao"}
    labels = ["Tiêu cực", "Trung tính", "Tích cực"] if rating_groups else ["Tiêu cực", "Hỗn hợp", "Tích cực"]
    for sentiment in labels:
        if sentiment in trend_df.columns:
            color = SENTIMENT_COLORS[sentiment]
            label = rating_labels[sentiment] if rating_groups else sentiment
            fig.add_trace(
                go.Scatter(
                    x=trend_df.index,
                    y=trend_df[sentiment],
                    name=label,
                    mode="lines+markers",
                    line=dict(color=color, width=2.5),
                    marker=dict(size=5, color=color),
                    hovertemplate=f"<b>{label}</b> (%{{x}})<br>Số đánh giá: %{{y:,.0f}}<extra></extra>",
                )
            )
    fig.update_layout(yaxis_title="Số đánh giá / tháng", xaxis_title="Tháng đánh giá")
    fig.update_yaxes(tickformat=",.0f", rangemode="tozero", **_count_ticks([value for trace in fig.data for value in trace.y]))
    fig = apply_saas_theme(fig, height=max(height, 340))
    fig.update_layout(margin=dict(b=100), legend=dict(y=-0.32))
    if len(trend_df.index):
        step = max(1, (len(trend_df.index) + 3) // 4)
        ticks = list(trend_df.index[::step])
        tick_text = []
        for value in ticks:
            month = pd.to_datetime(str(value), errors="coerce")
            tick_text.append(str(value) if pd.isna(month) else month.strftime("%m/%Y"))
        fig.update_xaxes(tickmode="array", tickvals=ticks, ticktext=tick_text)
    return fig


def chart_category_volume(cat_counts: pd.Series, height: int = 280) -> go.Figure:
    """Biểu đồ so sánh sản lượng đánh giá theo từng ngành hàng."""
    fig = go.Figure(
        data=[
            go.Bar(
                x=cat_counts.values,
                y=cat_counts.index,
                orientation="h",
                marker=dict(color=BRAND_PRIMARY, line=dict(width=0)),
                hovertemplate="<b>%{y}</b><br>Số đánh giá: %{x:,.0f}<extra></extra>",
                text=[format_number(v) for v in cat_counts.values],
                textposition="outside",
                textfont=dict(size=13, color=LABEL_COLOR),
                cliponaxis=False,
            )
        ]
    )
    fig.update_layout(xaxis_title="Số đánh giá hợp lệ", yaxis_title="", yaxis=dict(autorange="reversed"))
    fig.update_xaxes(tickformat=",.0f", range=_count_range(cat_counts.values), **_count_ticks(cat_counts.values))
    return _horizontal_labels(apply_saas_theme(fig, height=height), cat_counts.index, height)


def chart_category_rating(cat_rating: pd.Series, height: int = 280) -> go.Figure:
    """Biểu đồ điểm số hài lòng trung bình theo ngành hàng kèm vạch tham chiếu 4.0."""
    fig = go.Figure(
        data=[
            go.Bar(
                x=cat_rating.values,
                y=cat_rating.index,
                orientation="h",
                marker=dict(color="#f59e0b", line=dict(width=0)),
                hovertemplate="<b>%{y}</b><br>Điểm trung bình: %{x:.2f} / 5 sao<extra></extra>",
                text=[f"{format_number(v, 2)} sao" for v in cat_rating.values],
                textposition="outside",
                textfont=dict(size=13, color=LABEL_COLOR),
                cliponaxis=False,
            )
        ]
    )
    fig.add_vline(x=4.0, line_dash="dash", line_color="#64748b")
    fig.update_layout(xaxis_title="Điểm trung bình (1–5 sao)", yaxis_title="", yaxis=dict(autorange="reversed"))
    fig.update_xaxes(range=[0, 6], tickvals=[0, 1, 2, 3, 4, 5])
    return _horizontal_labels(apply_saas_theme(fig, height=height), cat_rating.index, height)


def chart_platform_pie(plat_counts: pd.Series, height: int = 270) -> go.Figure:
    """Biểu đồ hình khuyên so sánh số đánh giá thu thập từ từng sàn."""
    fig = go.Figure(
        data=[
            go.Pie(
                labels=plat_counts.index,
                values=plat_counts.values,
                hole=0.55,
                marker=dict(colors=["#6366f1", "#0ea5e9", "#14b8a6"]),
                hovertemplate="<b>%{label}</b><br>Số đánh giá: %{value:,.0f}<br>Tỷ lệ: %{percent:.1%}<extra></extra>",
                textinfo="label+percent",
                textposition="outside",
                textfont=dict(size=14, color=LABEL_COLOR),
                automargin=True,
            )
        ]
    )
    fig.update_layout(showlegend=False)
    return apply_saas_theme(fig, height=height)


def chart_platform_bar(plat_rating: pd.Series, height: int = 270) -> go.Figure:
    """Biểu đồ cột so sánh điểm đánh giá giữa các sàn."""
    fig = go.Figure(
        data=[
            go.Bar(
                x=plat_rating.index,
                y=plat_rating.values,
                marker=dict(color="#10b981", line=dict(width=0)),
                hovertemplate="<b>%{x}</b><br>Điểm trung bình: %{y:.2f} / 5 sao<extra></extra>",
                text=[f"{format_number(v, 2)} sao" for v in plat_rating.values],
                textposition="outside",
                textfont=dict(size=13, color=LABEL_COLOR),
                cliponaxis=False,
            )
        ]
    )
    fig.update_layout(yaxis_title="Điểm trung bình (1–5 sao)", xaxis_title="", yaxis=dict(range=[0, 5.9], tickvals=[0, 1, 2, 3, 4, 5]))
    return apply_saas_theme(fig, height=height)


def chart_absa_stacked_matrix(counts_df: pd.DataFrame, height: int = 340) -> go.Figure:
    """Ma trận ABSA: Biểu đồ thanh xếp chồng (Horizontal Stacked Bar) Khía cạnh x Sắc thái kèm số lượng và %."""
    fig = go.Figure()
    sentiments = ["Tiêu cực", "Chưa rõ cảm xúc", "Hỗn hợp", "Tích cực"]
    
    # Tính tổng đánh giá cho mỗi khía cạnh
    row_totals = counts_df.sum(axis=1)

    for sentiment in sentiments:
        if sentiment in counts_df.columns:
            counts = counts_df[sentiment]
            pcts = [(cnt / total * 100) if total > 0 else 0 for cnt, total in zip(counts, row_totals)]
            custom = [[cnt, pct] for cnt, pct in zip(counts, pcts)]
            
            fig.add_trace(
                go.Bar(
                    y=counts_df.index,
                    x=pcts,
                    name=sentiment,
                    orientation="h",
                    marker=dict(color=SENTIMENT_COLORS[sentiment], line=dict(width=0)),
                    customdata=custom,
                    text=[f"{format_number(cnt)}<br>{format_number(pct, 1)}%" if pct >= 8 else "" for cnt, pct in zip(counts, pcts)],
                    textposition="inside",
                    textfont=dict(size=13, color="#ffffff" if sentiment == "Trung tính" else "#0f172a"),
                    hovertemplate=f"<b>%{{y}}</b> - {sentiment}<br>Số lượng: %{{customdata[0]:,.0f}} nhận xét<br>Tỷ trọng: %{{customdata[1]:.1f}}%<extra></extra>",
                )
            )

    fig.update_layout(
        barmode="stack",
        xaxis=dict(title="Tỷ trọng phản hồi (%)", range=[0, 100], ticksuffix="%"),
        yaxis=dict(title="", autorange="reversed"),
    )
    fig = apply_saas_theme(fig, height=max(height, 400))
    fig.update_layout(margin=dict(b=112), legend=dict(y=-0.25))
    return _horizontal_labels(fig, counts_df.index, max(height, 400))


def chart_aspect_frequency(aspect_counts: pd.DataFrame, height: int = 270) -> go.Figure:
    """Biểu đồ tần suất các khía cạnh của một sản phẩm đơn lẻ."""
    fig = go.Figure(
        data=[
            go.Bar(
                x=aspect_counts["Số lượt nhắc"],
                y=aspect_counts["Khía cạnh"],
                orientation="h",
                marker=dict(color="#2563eb", line=dict(width=0)),
                hovertemplate="<b>%{y}</b><br>Số lượt nhắc: %{x:,.0f}<extra></extra>",
                text=[format_number(value) for value in aspect_counts["Số lượt nhắc"]],
                textposition="outside",
                textfont=dict(size=13, color=LABEL_COLOR),
                cliponaxis=False,
            )
        ]
    )
    fig.update_layout(xaxis_title="Số lần được đề cập", yaxis_title="", yaxis=dict(autorange="reversed"))
    fig.update_xaxes(tickformat=",.0f", range=_count_range(aspect_counts["Số lượt nhắc"]), **_count_ticks(aspect_counts["Số lượt nhắc"]))
    return _horizontal_labels(apply_saas_theme(fig, height=height), aspect_counts["Khía cạnh"], height)
