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
    "Tích cực": "#087F5B",
    "Trung tính": "#59677D",
    "Chưa rõ cảm xúc": "#59677D",
    "Hỗn hợp": "#A56507",
    "Tiêu cực": "#C43D4C",
}

BRAND_PRIMARY = "#2454D6"
BRAND_SECONDARY = "#3877E4"
CATEGORY_PALETTE = ["#183B80", "#2454D6", "#3877E4", "#5498E8", "#89B7F0", "#B8D2F7", "#D7E5FA"]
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
    row_heights = [max(38, 18 * (label.count("<br>") + 1) + 14) for label in wrapped]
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
        font=dict(family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif", size=14, color=LABEL_COLOR),
        colorway=CATEGORY_PALETTE,
        margin=dict(t=28, r=24, l=20, b=42),
        autosize=True,
        hoverlabel=dict(
            bgcolor="#ffffff",
            bordercolor="#D7E1EF",
            font_size=14,
            font_family="Inter, sans-serif",
            font_color="#10233F",
        ),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.28,
            xanchor="left",
            x=0,
            title_text="",
            font=dict(size=14, color=LABEL_COLOR),
        ),
    )
    fig.update_xaxes(
        showline=False,
        zeroline=False,
        gridcolor="#E8EEF6",
        tickfont=dict(size=14, color="#475569"),
        title_font=dict(size=14, color=LABEL_COLOR),
        separatethousands=True,
        automargin=True,
    )
    fig.update_yaxes(
        showline=False,
        zeroline=False,
        gridcolor="#E8EEF6",
        tickfont=dict(size=14, color="#475569"),
        title_font=dict(size=14, color=LABEL_COLOR),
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
            f'<h3 class="chart-title">{escape(title)}</h3>'
            f'<p class="chart-subtitle">{escape(subtitle)}</p>'
            f'</div>',
            unsafe_allow_html=True,
        )
        plot_options = {}
        if isinstance(fig.layout.meta, dict) and fig.layout.meta.get("streamlit_key"):
            plot_options["key"] = str(fig.layout.meta["streamlit_key"])
        st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False, "responsive": True}, **plot_options)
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
                textfont=dict(size=14, color=LABEL_COLOR),
                cliponaxis=False,
            )
        ]
    )
    fig.update_layout(yaxis_title="Số đánh giá", xaxis_title="")
    fig.update_yaxes(tickformat=",.0f", range=_count_range(values), **_count_ticks(values))
    return apply_saas_theme(fig, height=height)


def chart_sentiment_donut(summary_df: pd.DataFrame, height: int = 340) -> go.Figure:
    """Show the same predicted sentiment counts as a compact composition chart."""
    labels = ["Tiêu cực", "Hỗn hợp", "Tích cực"]
    values = [int(summary_df.loc[label, "Số lượng đánh giá"]) if label in summary_df.index else 0 for label in labels]
    total = sum(values)
    fig = go.Figure(go.Pie(
        labels=labels,
        values=values,
        hole=0.62,
        sort=False,
        direction="clockwise",
        marker=dict(colors=[SENTIMENT_COLORS[label] for label in labels], line=dict(color="#ffffff", width=3)),
        # A fixed decimal keeps 20,0% consistent beside 16,6%.
        texttemplate="%{percent:.1%}",
        textposition="inside",
        insidetextorientation="horizontal",
        textfont=dict(size=14, color="#ffffff"),
        hovertemplate="<b>%{label}</b><br>Số đánh giá: %{value:,.0f}<br>Tỷ lệ: %{percent:.1%}<extra></extra>",
    ))
    fig = apply_saas_theme(fig, height=height)
    fig.update_layout(
        margin=dict(t=10, r=12, l=12, b=78),
        legend=dict(traceorder="normal", y=-0.12, x=0.5, xanchor="center"),
        annotations=[
            dict(text=f"<b>{format_number(total)}</b>", x=0.5, y=0.54, showarrow=False,
                 font=dict(size=30, color="#142B4B")),
            dict(text="đánh giá có kết quả", x=0.5, y=0.39, showarrow=False,
                 font=dict(size=14, color="#526580")),
        ],
    )
    return fig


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
                marker=dict(color=BRAND_SECONDARY, line=dict(width=0)),
                hovertext=[escape(str(label)) for label in labels],
                customdata=pcts,
                hovertemplate="<b>%{hovertext}</b><br>Số lượng: %{x:,.0f} dòng<br>Tỷ lệ: %{customdata:.1f}%<extra></extra>",
                text=[f"{format_number(v)} ({format_number(p, 1)}%)" for v, p in zip(values, pcts)],
                textposition="outside",
                textfont=dict(size=14, color=LABEL_COLOR),
                cliponaxis=False,
            )
        ]
    )
    fig.update_layout(xaxis_title="Số dòng dữ liệu", yaxis_title="", yaxis=dict(autorange="reversed"))
    fig.update_xaxes(tickformat=",.0f", nticks=3, tickangle=0, range=_count_range(values, 1.5), **_count_ticks(values))
    return _horizontal_labels(apply_saas_theme(fig, height=height), labels, height)


def chart_sentiment_trend(
    trend_df: pd.DataFrame, height: int = 280, *, rating_groups: bool = False
) -> go.Figure:
    """Display the source of the three groups in both legend and tooltip."""
    fig = go.Figure()
    # Markers on every month merge into a thick band once the series is long.
    long_series = len(trend_df.index) > 24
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
                    mode="lines" if long_series else "lines+markers",
                    line=dict(color=color, width=1.8 if long_series else 2.5),
                    marker=dict(size=5, color=color),
                    hovertext=[escape(str(month)) for month in trend_df.index],
                    hovertemplate=f"<b>{escape(label)}</b> (%{{hovertext}})<br>Số đánh giá: %{{y:,.0f}}<extra></extra>",
                )
            )
    fig.update_layout(yaxis_title="Số đánh giá / tháng", xaxis_title="Tháng đánh giá")
    fig.update_yaxes(tickformat=",.0f", rangemode="tozero", **_count_ticks([value for trace in fig.data for value in trace.y]))
    fig = apply_saas_theme(fig, height=max(height, 340))
    fig.update_layout(margin=dict(b=100), legend=dict(y=-0.32))
    if len(trend_df.index):
        ticks, tick_text = _month_ticks(trend_df.index)
        fig.update_xaxes(tickmode="array", tickvals=ticks, ticktext=tick_text)
    return fig


def _month_ticks(index) -> tuple[list[str], list[str]]:
    """Use regular year or quarter marks instead of every n-th available month."""
    labels = [str(value) for value in index]
    months = pd.to_datetime(pd.Series(labels), format="%Y-%m", errors="coerce")
    if months.isna().any():
        step = max(1, (len(labels) + 3) // 4)
        return labels[::step], [escape(label) for label in labels[::step]]
    span = pd.period_range(months.min(), months.max(), freq="M")
    if len(span) > 24:
        marks = [month for month in span if month.month == 1]
        return [str(month) for month in marks], [str(month.year) for month in marks]
    marks = list(span) if len(span) <= 4 else [month for month in span if month.month in (1, 4, 7, 10)]
    return [str(month) for month in marks], [month.strftime("%m/%Y") for month in marks]


def chart_category_volume(cat_counts: pd.Series, height: int = 280) -> go.Figure:
    """Biểu đồ so sánh sản lượng đánh giá theo từng ngành hàng."""
    fig = go.Figure(
        data=[
            go.Bar(
                x=cat_counts.values,
                y=cat_counts.index,
                orientation="h",
                marker=dict(color=BRAND_PRIMARY, line=dict(width=0)),
                hovertext=[escape(str(label)) for label in cat_counts.index],
                hovertemplate="<b>%{hovertext}</b><br>Số đánh giá: %{x:,.0f}<extra></extra>",
                text=[format_number(v) for v in cat_counts.values],
                textposition="outside",
                textfont=dict(size=14, color=LABEL_COLOR),
                cliponaxis=False,
            )
        ]
    )
    fig.update_layout(xaxis_title="Số đánh giá hợp lệ", yaxis_title="", yaxis=dict(autorange="reversed"))
    fig.update_xaxes(tickformat=",.0f", nticks=3, tickangle=0, range=_count_range(cat_counts.values), **_count_ticks(cat_counts.values))
    return _horizontal_labels(apply_saas_theme(fig, height=height), cat_counts.index, height)


def chart_category_rating(cat_rating: pd.Series, height: int = 280) -> go.Figure:
    """Biểu đồ điểm số hài lòng trung bình theo ngành hàng kèm vạch tham chiếu 4.0."""
    fig = go.Figure(
        data=[
            go.Bar(
                x=cat_rating.values,
                y=cat_rating.index,
                orientation="h",
                marker=dict(color=BRAND_PRIMARY, line=dict(width=0)),
                hovertext=[escape(str(label)) for label in cat_rating.index],
                hovertemplate="<b>%{hovertext}</b><br>Điểm trung bình: %{x:.2f} / 5 sao<extra></extra>",
                text=[f"{format_number(v, 2)} sao" for v in cat_rating.values],
                textposition="outside",
                textfont=dict(size=14, color=LABEL_COLOR),
                cliponaxis=False,
            )
        ]
    )
    fig.add_vline(x=4.0, line_dash="dash", line_color="#59677D")
    fig.update_layout(xaxis_title="Điểm trung bình (1–5 sao)", yaxis_title="", yaxis=dict(autorange="reversed"))
    fig.update_xaxes(range=[0, 6], tickvals=[0, 1, 2, 3, 4, 5])
    return _horizontal_labels(apply_saas_theme(fig, height=height), cat_rating.index, height)


def chart_category_dots(cat_stats: pd.DataFrame, height: int = 360) -> go.Figure:
    """One named row per category: position is the score, size the 1-2 star rate."""
    labels = cat_stats["category"].astype(str).tolist()
    totals = cat_stats["total_reviews"].tolist()
    ratings = cat_stats["avg_rating"].tolist()
    rates = cat_stats["negative_rate"].tolist()
    maximum_rate = max(rates, default=0)
    fig = go.Figure(go.Scatter(
        x=ratings,
        y=labels,
        mode="markers+text",
        marker=dict(
            color=BRAND_PRIMARY,
            # Zero rates still need a visible location; hover retains their exact 0%.
            size=[max(float(rate), 1e-6) for rate in rates],
            sizemode="area",
            sizeref=2 * maximum_rate / (26 ** 2) if maximum_rate > 0 else 1,
            sizemin=5,
            opacity=0.85,
            line=dict(color="#183B80", width=1),
        ),
        text=[format_number(value, 2) for value in ratings],
        textposition="middle right",
        textfont=dict(size=14, color=LABEL_COLOR),
        customdata=[[escape(label), rate, total] for label, rate, total in zip(labels, rates, totals)],
        hovertemplate="<b>%{customdata[0]}</b><br>Số đánh giá: %{customdata[2]:,.0f}"
                      "<br>Điểm trung bình: %{x:.2f} / 5"
                      "<br>Tỷ lệ 1–2 sao: %{customdata[1]:.1f}%<extra></extra>",
        cliponaxis=False,
    ))
    # A point chart may magnify the upper band, but must not crop a lower score.
    finite_ratings = [float(value) for value in ratings if pd.notna(value)]
    lower_bound = 3 if finite_ratings and min(finite_ratings) >= 3 else 0
    wrapped = [_wrapped_label(label, width=26) for label in labels]
    tick_text = [f'{name}<br><span style="color:#526580;font-size:14px">{format_number(total)} đánh giá</span>'
                 for name, total in zip(wrapped, totals)]
    row_heights = [18 * (label.count("<br>") + 2) + 12 for label in wrapped]
    fig = apply_saas_theme(fig, height=max(height, sum(row_heights) + 110))
    fig.update_xaxes(title_text="Điểm trung bình (sao)", range=[lower_bound, 5.25],
                     dtick=0.5 if lower_bound else 1)
    fig.update_yaxes(tickmode="array", tickvals=labels, ticktext=tick_text, autorange="reversed")
    fig.add_vline(x=4, line_dash="dot", line_color="#7F98BC",
                  annotation_text="Mốc 4 sao", annotation_position="top",
                  annotation_font=dict(size=14, color="#526580"))
    fig.update_layout(showlegend=False, margin=dict(t=34, b=55, l=135, r=30))
    return fig


def chart_rating_dots(ratings: pd.Series, height: int = 280) -> go.Figure:
    """Compare star averages with points rather than cropped bar lengths."""
    labels = list(ratings.index)
    values = list(ratings.values)
    fig = go.Figure(go.Scatter(
        x=values,
        y=labels,
        mode="markers+text",
        marker=dict(color=BRAND_PRIMARY, size=12, line=dict(color="#ffffff", width=2)),
        hovertext=[escape(str(label)) for label in labels],
        hovertemplate="<b>%{hovertext}</b><br>Điểm trung bình: %{x:.2f} / 5 sao<extra></extra>",
        text=[format_number(value, 2) for value in values],
        textposition="middle right",
        textfont=dict(size=14, color=LABEL_COLOR),
        cliponaxis=False,
    ))
    fig = _horizontal_labels(apply_saas_theme(fig, height=height), labels, height)
    fig.update_xaxes(title_text="Điểm trung bình (sao)", range=[0, 5.5], tickvals=[0, 1, 2, 3, 4, 5])
    fig.update_yaxes(title_text="", autorange="reversed")
    fig.add_vline(x=4, line_dash="dot", line_color="#7F98BC",
                  annotation_text="Mốc 4 sao", annotation_position="top",
                  annotation_font=dict(size=14, color="#526580"))
    fig.update_layout(showlegend=False)
    return fig


def chart_platform_pie(plat_counts: pd.Series, height: int = 270) -> go.Figure:
    """Biểu đồ hình khuyên so sánh số đánh giá thu thập từ từng sàn."""
    fig = go.Figure(
        data=[
            go.Pie(
                labels=plat_counts.index,
                values=plat_counts.values,
                hole=0.55,
                marker=dict(colors=CATEGORY_PALETTE),
                hovertext=[escape(str(label)) for label in plat_counts.index],
                hovertemplate="<b>%{hovertext}</b><br>Số đánh giá: %{value:,.0f}<br>Tỷ lệ: %{percent:.1%}<extra></extra>",
                text=[escape(str(label)) for label in plat_counts.index],
                textinfo="text+percent",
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
                marker=dict(color=BRAND_PRIMARY, line=dict(width=0)),
                hovertext=[escape(str(label)) for label in plat_rating.index],
                hovertemplate="<b>%{hovertext}</b><br>Điểm trung bình: %{y:.2f} / 5 sao<extra></extra>",
                text=[f"{format_number(v, 2)} sao" for v in plat_rating.values],
                textposition="outside",
                textfont=dict(size=14, color=LABEL_COLOR),
                cliponaxis=False,
            )
        ]
    )
    fig.update_layout(yaxis_title="Điểm trung bình (1–5 sao)", xaxis_title="", yaxis=dict(range=[0, 5.9], tickvals=[0, 1, 2, 3, 4, 5]))
    fig.update_xaxes(tickmode="array", tickvals=list(plat_rating.index),
                     ticktext=[escape(str(label)) for label in plat_rating.index])
    return apply_saas_theme(fig, height=height)


def negative_share_order(counts_df: pd.DataFrame, negative: str = "Tiêu cực") -> list:
    """Row positions from the highest negative share, shared by chart and table."""
    totals = counts_df.sum(axis=1)
    share = counts_df.get(negative, pd.Series(0, index=counts_df.index)).div(totals.where(totals.gt(0))).fillna(0)
    return share.reset_index(drop=True).sort_values(ascending=False, kind="stable").index.tolist()


def chart_absa_stacked_matrix(counts_df: pd.DataFrame, height: int = 340) -> go.Figure:
    """Keep aspect pair counts while sorting their displayed negative shares."""
    fig = go.Figure()
    sentiments = ["Tiêu cực", "Chưa rõ cảm xúc", "Hỗn hợp", "Tích cực"]
    row_totals = counts_df.sum(axis=1)
    positions = negative_share_order(counts_df)
    displayed = counts_df.iloc[positions]
    row_totals = row_totals.iloc[positions]
    row_opacity = [0.35 if total < 10 else 1 for total in row_totals]

    for sentiment in sentiments:
        if sentiment in displayed.columns:
            counts = displayed[sentiment]
            pcts = [(cnt / total * 100) if total > 0 else 0 for cnt, total in zip(counts, row_totals)]
            custom = [[cnt, pct, total] for cnt, pct, total in zip(counts, pcts, row_totals)]

            fig.add_trace(
                go.Bar(
                    y=displayed.index,
                    x=pcts,
                    name=sentiment,
                    orientation="h",
                    marker=dict(color=SENTIMENT_COLORS[sentiment], opacity=row_opacity, line=dict(width=0)),
                    customdata=custom,
                    hovertext=[escape(str(label)) for label in displayed.index],
                    text=[f"{format_number(cnt)}<br>{format_number(pct, 1)}%" if pct >= 8 else "" for cnt, pct in zip(counts, pcts)],
                    textposition="inside",
                    textangle=0,
                    insidetextanchor="middle",
                    textfont=dict(size=14, color=["#142b4b" if total < 10 else "#ffffff" for total in row_totals]),
                    # One line fits the gap between rows, so it hides no figures.
                    hovertemplate=f"<b>%{{hovertext}}</b> · {escape(sentiment)}: %{{customdata[0]:,.0f}}/%{{customdata[2]:,.0f}} (%{{customdata[1]:.1f}}%)<extra></extra>",
                )
            )

    fig.update_layout(
        barmode="stack",
        bargap=0.4,
        xaxis=dict(title="Tỷ trọng phản hồi (%)", range=[0, 100], ticksuffix="%"),
        yaxis=dict(title="", autorange="reversed"),
    )
    fig = apply_saas_theme(fig, height=max(height, 400))
    fig = _horizontal_labels(fig, displayed.index, max(height, 400))
    # Built-in aspect names are short enough to stay on one line.  Wrapping
    # them at the generic category width makes Plotly's copied SVG text join
    # words across ``<br>`` (for example, ``kháchhàng``), which is both hard
    # to read and confusing for screen readers.
    wrapped = [_wrapped_label(label, width=24) for label in displayed.index]
    # Keep the sample size separated from the aspect name. Plotly renders a
    # line-break suffix as adjacent text in copied SVG text, which made labels
    # such as ``Đóng góin`` look like spelling errors.
    # A segment too narrow for its own text is written under the aspect name.
    narrow = [
        " · ".join(
            f"{sentiment}: {format_number(row[sentiment])} ({format_number(row[sentiment] / total * 100, 1)}%)"
            for sentiment in sentiments
            if sentiment in displayed.columns and 0 < row[sentiment] < 0.08 * total
        )
        for (_, row), total in zip(displayed.iterrows(), row_totals)
    ]
    tick_text = [
        f'<span style="color:{"#526580" if total < 10 else LABEL_COLOR}">{label} '
        f'(n = {format_number(total)})</span>'
        + (f' <br><span style="color:#526580;font-size:14px">{note}</span>' if note else "")
        for label, total, note in zip(wrapped, row_totals, narrow)
    ]
    row_heights = [max(68, 18 * (label.count("<br>") + 2) + 14) for label in wrapped]
    fig.update_yaxes(ticktext=tick_text)
    fig.update_layout(
        height=max(height, sum(row_heights) + 150, 400),
        margin=dict(b=100, l=135, r=24),
        legend=dict(y=-0.18, traceorder="normal"),
        uniformtext=dict(minsize=11, mode="hide"),
    )
    return fig


def chart_aspect_frequency(aspect_counts: pd.DataFrame, height: int = 270) -> go.Figure:
    """Biểu đồ tần suất các khía cạnh của một sản phẩm đơn lẻ."""
    fig = go.Figure(
        data=[
            go.Bar(
                x=aspect_counts["Số lượt nhắc"],
                y=aspect_counts["Khía cạnh"],
                orientation="h",
                marker=dict(color=BRAND_PRIMARY, line=dict(width=0)),
                hovertext=[escape(str(label)) for label in aspect_counts["Khía cạnh"]],
                hovertemplate="<b>%{hovertext}</b><br>%{x:,.0f} đánh giá có nhắc tới<extra></extra>",
                text=[format_number(value) for value in aspect_counts["Số lượt nhắc"]],
                textposition="outside",
                textfont=dict(size=14, color=LABEL_COLOR),
                cliponaxis=False,
            )
        ]
    )
    fig.update_layout(xaxis_title="Số đánh giá có nhắc tới", yaxis_title="", yaxis=dict(autorange="reversed"))
    fig.update_xaxes(tickformat=",.0f", nticks=3, tickangle=0, range=_count_range(aspect_counts["Số lượt nhắc"]), **_count_ticks(aspect_counts["Số lượt nhắc"]))
    # Keep Vietnamese aspect names intact in the axis labels.  The generic
    # category wrapping width splits ``Chăm sóc khách hàng`` between words,
    # and Plotly then exposes it as ``Chăm sóc kháchhàng`` in copied text.
    labels = list(aspect_counts["Khía cạnh"])
    wrapped = [_wrapped_label(label, width=24) for label in labels]
    row_heights = [max(38, 18 * (label.count("<br>") + 1) + 14) for label in wrapped]
    figure = apply_saas_theme(fig, height=height)
    figure.update_yaxes(tickmode="array", tickvals=labels, ticktext=wrapped, automargin=True)
    figure.update_layout(height=max(height, sum(row_heights) + 100), margin=dict(l=122, r=65))
    return figure
