"""Readable chart layouts retain their source values and share one native card."""

import unittest
from unittest.mock import patch

import pandas as pd

from ui.charts import (
    BRAND_PRIMARY,
    chart_absa_stacked_matrix,
    chart_aspect_frequency,
    chart_category_dots,
    chart_category_rating,
    chart_category_volume,
    chart_data_health,
    chart_platform_bar,
    chart_platform_pie,
    chart_sentiment_distribution,
    chart_sentiment_trend,
    render_chart_card,
)


class ChartReadabilityTests(unittest.TestCase):
    def test_small_count_axes_never_repeat_rounded_half_tick_labels(self):
        summary = pd.DataFrame({"Số lượng đánh giá": [2, 1, 1]}, index=["Tiêu cực", "Trung tính", "Tích cực"])
        distribution = chart_sentiment_distribution(summary, rating_groups=True)
        self.assertEqual(distribution.layout.yaxis.dtick, 1)
        for chart in (
            chart_data_health(pd.Series([2, 1], index=["Hợp lệ", "Trùng"])),
            chart_category_volume(pd.Series([2, 1], index=["A", "B"])),
            chart_aspect_frequency(pd.DataFrame({"Khía cạnh": ["Giá cả"], "Số lượt nhắc": [1]})),
        ):
            self.assertEqual(chart.layout.xaxis.dtick, 1)
        trend = chart_sentiment_trend(pd.DataFrame({"Tích cực": [1, 2]}, index=["2026-01", "2026-02"]))
        self.assertEqual(trend.layout.yaxis.dtick, 1)

    def test_rating_distribution_keeps_values_and_labels_clear_of_bars(self):
        frame = pd.DataFrame({"Số lượng đánh giá": [950, 452, 7520]}, index=["Tiêu cực", "Trung tính", "Tích cực"])
        figure = chart_sentiment_distribution(frame, rating_groups=True)
        trace = figure.data[0]
        self.assertEqual(list(trace.x), ["1–2 sao", "3 sao", "4–5 sao"])
        self.assertEqual(list(trace.y), [950, 452, 7520])
        self.assertEqual(trace.textposition, "outside")
        self.assertEqual(trace.textfont.color, "#334155")
        self.assertFalse(trace.cliponaxis)
        self.assertIn("<br>", trace.texttemplate)
        self.assertEqual(figure.layout.yaxis.range[0], 0)
        self.assertGreater(figure.layout.yaxis.range[1], 7520)
        self.assertGreaterEqual(figure.layout.xaxis.tickfont.size, 13)

    def test_health_labels_wrap_without_changing_categories_or_counts(self):
        label = "Nội dung không đủ thông tin để phân tích"
        series = pd.Series([8922, 12], index=[label, "Đánh giá trùng"])
        figure = chart_data_health(series)
        trace = figure.data[0]
        self.assertEqual(list(trace.y), list(series.index))
        self.assertEqual(list(trace.x), [8922, 12])
        self.assertEqual(trace.textposition, "outside")
        self.assertIn("<br>", figure.layout.yaxis.ticktext[0])
        self.assertEqual(figure.layout.xaxis.range[0], 0)

    def test_long_category_rows_keep_all_values_and_rating_reference(self):
        names = [f"Ngành hàng có tên rất dài cần hiển thị đầy đủ số {i}" for i in range(8)]
        series = pd.Series(range(1, 9), index=names)
        counts = chart_category_volume(series)
        self.assertEqual(list(counts.data[0].y), names)
        self.assertEqual(list(counts.data[0].x), list(series.values))
        self.assertGreater(counts.layout.height, 280)
        self.assertEqual(counts.data[0].marker.color, BRAND_PRIMARY)
        ratings = chart_category_rating(pd.Series([4.38, 3.9], index=names[:2]))
        self.assertEqual(ratings.data[0].orientation, "h")
        self.assertEqual(list(ratings.data[0].x), [4.38, 3.9])
        self.assertEqual(list(ratings.data[0].y), names[:2])
        self.assertEqual(ratings.layout.xaxis.range[0], 0)
        self.assertEqual(ratings.layout.shapes[0].x0, 4)
        self.assertEqual(ratings.layout.shapes[0].x1, 4)

    def test_aspect_chart_retains_zero_rows_and_handles_empty_input(self):
        frame = pd.DataFrame({"Khía cạnh": ["Giao hàng", "Chăm sóc khách hàng"], "Số lượt nhắc": [120, 0]})
        figure = chart_aspect_frequency(frame)
        self.assertEqual(list(figure.data[0].x), [120, 0])
        self.assertEqual(list(figure.data[0].y), frame["Khía cạnh"].tolist())
        self.assertEqual(figure.data[0].textposition, "outside")
        self.assertGreater(figure.layout.xaxis.range[1], 120)
        empty = chart_aspect_frequency(frame.iloc[:0])
        self.assertEqual(list(empty.data[0].x), [])
        self.assertEqual(list(empty.layout.xaxis.range), [0, 1])

    def test_trend_keeps_time_series_and_places_legend_below_plot(self):
        months = [f"2026-{month:02d}" for month in range(1, 13)]
        frame = pd.DataFrame({"Tiêu cực": list(range(12)), "Tích cực": list(range(10, 22))}, index=months)
        figure = chart_sentiment_trend(frame, rating_groups=True)
        self.assertEqual(list(figure.data[0].x), months)
        self.assertEqual(list(figure.data[0].y), list(range(12)))
        self.assertEqual([trace.name for trace in figure.data], ["1–2 sao", "4–5 sao"])
        self.assertLess(figure.layout.legend.y, 0)
        self.assertGreaterEqual(figure.layout.margin.b, 100)
        self.assertEqual(figure.layout.xaxis.ticktext[0], "01/2026")
        self.assertLessEqual(len(figure.layout.xaxis.tickvals), 4)

    def test_long_trend_uses_year_marks_and_plain_lines(self):
        months = pd.period_range("2017-06", "2026-06", freq="M").astype(str)
        figure = chart_sentiment_trend(pd.DataFrame({"Tích cực": range(len(months))}, index=months))
        self.assertEqual(list(figure.layout.xaxis.ticktext), [str(year) for year in range(2018, 2027)])
        self.assertEqual(figure.data[0].mode, "lines")

    def test_category_rows_name_every_point_and_keep_low_scores_visible(self):
        frame = pd.DataFrame({"category": ["Bình đun", "Sách"], "total_reviews": [1973, 5],
                              "avg_rating": [4.04, 2.5], "negative_rate": [18.3, 0.0]})
        figure = chart_category_dots(frame)
        self.assertEqual(list(figure.data[0].x), [4.04, 2.5])
        self.assertEqual(list(figure.data[0].y), ["Bình đun", "Sách"])
        self.assertIn("Bình đun", figure.layout.yaxis.ticktext[0])
        self.assertIn("1.973 đánh giá", figure.layout.yaxis.ticktext[0])
        self.assertEqual(figure.layout.xaxis.range[0], 0)

    def test_narrow_segments_are_written_beside_the_aspect_name(self):
        counts = pd.DataFrame({"Tiêu cực": [453], "Hỗn hợp": [6], "Tích cực": [1202]}, index=["Đóng gói"])
        figure = chart_absa_stacked_matrix(counts)
        self.assertIn("Hỗn hợp: 6 (0,4%)", figure.layout.yaxis.ticktext[0])

    def test_stacked_aspects_preserve_counts_and_percentages(self):
        counts = pd.DataFrame({"Tiêu cực": [2, 0], "Tích cực": [3, 0]}, index=["Chất lượng", "Giao hàng"])
        figure = chart_absa_stacked_matrix(counts)
        self.assertEqual(list(figure.data[0].x), [40.0, 0])
        self.assertEqual(list(figure.data[1].x), [60.0, 0])
        self.assertEqual(figure.data[0].customdata[0][0], 2)
        self.assertEqual(figure.data[1].customdata[0][0], 3)
        self.assertEqual(list(figure.layout.xaxis.range), [0, 100])
        self.assertLess(figure.layout.legend.y, 0)

    def test_platform_charts_keep_samples_and_use_honest_rating_scale(self):
        counts = pd.Series([100, 20], index=["Tiki", "Shopee"])
        pie = chart_platform_pie(counts)
        self.assertEqual(list(pie.data[0].values), [100, 20])
        self.assertEqual(list(pie.data[0].labels), ["Tiki", "Shopee"])
        self.assertEqual(pie.data[0].textposition, "outside")
        rating = chart_platform_bar(pd.Series([4.38, 3.9], index=counts.index))
        self.assertEqual(list(rating.data[0].y), [4.38, 3.9])
        self.assertEqual(rating.layout.yaxis.range[0], 0)
        self.assertFalse(rating.data[0].cliponaxis)


class NativeChartCardTests(unittest.TestCase):
    def test_header_and_graph_share_native_container_with_stable_key(self):
        active = []
        events = []

        class Card:
            def __enter__(self):
                active.append(True)
                events.append("enter")

            def __exit__(self, *_):
                active.pop()
                events.append("exit")

        def markdown(html, **kwargs):
            self.assertTrue(active)
            self.assertIn("&lt;tiêu đề&gt;", html)
            self.assertNotIn('class="chart-card"', html)
            events.append("header")

        def plot(fig, **kwargs):
            self.assertTrue(active)
            self.assertEqual(kwargs["width"], "stretch")
            self.assertTrue(kwargs["config"]["responsive"])
            self.assertIsNone(kwargs["theme"])
            events.append("graph")

        figure = chart_platform_bar(pd.Series([4.0], index=["Tiki"]))
        with patch("ui.charts.st.container", side_effect=lambda **kwargs: Card()) as container, \
             patch("ui.charts.st.markdown", side_effect=markdown), \
             patch("ui.charts.st.plotly_chart", side_effect=plot):
            render_chart_card("<tiêu đề>", "mô tả", figure)
            first_key = container.call_args.kwargs["key"]
            render_chart_card("<tiêu đề>", "mô tả", figure)
            self.assertEqual(container.call_args.kwargs["key"], first_key)
            self.assertTrue(first_key.startswith("chart_"))
            self.assertTrue(container.call_args.kwargs["border"])
            def action():
                self.assertTrue(active)
                events.append("action")
            render_chart_card("<tiêu đề>", "mô tả", figure, actions=action)
        self.assertEqual(events, ["enter", "header", "graph", "exit"] * 2 + ["enter", "header", "graph", "action", "exit"])


if __name__ == "__main__":
    unittest.main()
