"""
Stock Market Visualizer

A desktop app built with Flet that fetches historical prices from Alpha Vantage
and shows charts, moving averages, key statistics and a two-stock comparison.

Run:  python -m app.main
"""

from __future__ import annotations

import flet as ft
import flet_charts as fch

from app.analysis import RANGES, compute_stats, filter_range, moving_average, percent_from_start
from app.config import CACHE_PATH, CACHE_TTL_HOURS, get_api_key
from app.services.cache import ResponseCache
from app.services.stock_service import PricePoint, StockAPIError, StockService

PRIMARY, SECONDARY = ft.Colors.BLUE_600, ft.Colors.ORANGE_600
SMA_COLORS = {20: ft.Colors.GREEN_600, 50: ft.Colors.PURPLE_400}


def stat_card(label: str, value: str, color: str | None = None) -> ft.Container:
    return ft.Container(
        content=ft.Column(
            [
                ft.Text(label, size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Text(value, size=18, weight=ft.FontWeight.BOLD, color=color),
            ],
            spacing=2,
            tight=True,
        ),
        padding=12,
        border_radius=10,
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
        width=175,
    )


def build_chart(
    days: list, series: list[tuple[str, list[float | None], str, bool]], y_suffix: str = ""
) -> fch.LineChart:
    """series = [(name, values aligned with days, color, dashed)]"""
    lines = []
    all_values = []
    for _name, values, color, dashed in series:
        pts = [fch.LineChartDataPoint(i, v) for i, v in enumerate(values) if v is not None]
        all_values += [v for v in values if v is not None]
        lines.append(
            fch.LineChartData(
                points=pts,
                color=color,
                stroke_width=2 if dashed else 3,
                dash_pattern=[6, 4] if dashed else None,
                curved=False,
            )
        )
    lo, hi = min(all_values), max(all_values)
    pad = (hi - lo) * 0.08 or 1
    step = max(1, len(days) // 6)
    return fch.LineChart(
        data_series=lines,
        min_y=lo - pad,
        max_y=hi + pad,
        min_x=0,
        max_x=len(days) - 1,
        expand=True,
        left_axis=fch.ChartAxis(label_size=56, show_min=False, show_max=False),
        bottom_axis=fch.ChartAxis(
            labels=[
                fch.ChartAxisLabel(value=i, label=ft.Text(days[i].strftime("%b %d '%y"), size=11))
                for i in range(0, len(days), step)
            ],
            label_size=28,
        ),
        horizontal_grid_lines=fch.ChartGridLines(color=ft.Colors.OUTLINE_VARIANT, width=0.5),
        tooltip=fch.LineChartTooltip(bgcolor=ft.Colors.INVERSE_SURFACE),
    )


def main(page: ft.Page):
    page.title = "Stock Market Visualizer"
    page.window.width = 1150
    page.window.height = 800
    page.padding = 24
    page.theme_mode = ft.ThemeMode.SYSTEM

    symbol_input = ft.TextField(
        label="Stock symbol", value="IBM", width=170, capitalization=ft.TextCapitalization.CHARACTERS
    )
    compare_input = ft.TextField(
        label="Compare with (optional)", width=200, capitalization=ft.TextCapitalization.CHARACTERS
    )
    range_dropdown = ft.Dropdown(
        label="Range", width=120, value="3M", options=[ft.DropdownOption(key=k, text=k) for k in RANGES]
    )
    sma20 = ft.Checkbox(label="SMA 20", value=True)
    sma50 = ft.Checkbox(label="SMA 50")
    status = ft.Text("")
    spinner = ft.ProgressRing(width=20, height=20, visible=False)
    stats_row = ft.Row(wrap=True, spacing=10)
    legend = ft.Row(spacing=16)
    chart_box = ft.Container(expand=True)

    service: StockService | None = None

    def get_service() -> StockService:
        nonlocal service
        if service is None:
            service = StockService(get_api_key(), cache=ResponseCache(CACHE_PATH, CACHE_TTL_HOURS))
        return service

    def legend_item(name: str, color: str) -> ft.Row:
        return ft.Row([ft.Container(width=14, height=4, bgcolor=color, border_radius=2), ft.Text(name, size=12)])

    def load(points_for: str, interval: str, days: int) -> list[PricePoint]:
        points = filter_range(get_service().fetch(points_for, interval), days)
        if len(points) < 2:
            raise StockAPIError(f"Not enough data for {points_for} in this range.")
        return points

    def render(_=None):
        symbol = (symbol_input.value or "").strip().upper()
        other = (compare_input.value or "").strip().upper()
        days, interval = RANGES[range_dropdown.value]
        if not symbol:
            status.value, status.color = "Please enter a stock symbol.", ft.Colors.RED
            page.update()
            return

        spinner.visible, status.value = True, f"Loading {symbol}…"
        page.update()
        try:
            points = load(symbol, interval, days)
            dates = [p.day for p in points]
            closes = [p.close for p in points]
            st = compute_stats(points, periods_per_year=252 if interval == "daily" else 52)
            up = st.change >= 0
            stats_row.controls = [
                stat_card("Last close", f"${st.last_close:,.2f}"),
                stat_card(
                    "Change",
                    f"{'+' if up else ''}{st.change:,.2f} ({st.change_pct:+.2f}%)",
                    ft.Colors.GREEN_700 if up else ft.Colors.RED_700,
                ),
                stat_card("High", f"${st.high:,.2f}"),
                stat_card("Low", f"${st.low:,.2f}"),
                stat_card("Avg volume", f"{st.avg_volume:,}"),
                stat_card("Volatility (ann.)", f"{st.volatility_pct:.1f}%" if st.volatility_pct else "–"),
            ]

            if other:
                # Comparison mode: rebase both to % change so different prices share one axis
                other_points = load(other, interval, days)
                other_by_day = {p.day: p.close for p in other_points}
                common = [d for d in dates if d in other_by_day]
                mine = {p.day: p.close for p in points}
                series = [
                    (symbol, percent_from_start([mine[d] for d in common]), PRIMARY, False),
                    (other, percent_from_start([other_by_day[d] for d in common]), SECONDARY, False),
                ]
                chart_dates, title = common, f"{symbol} vs {other}: % change"
            else:
                series = [(symbol, closes, PRIMARY, False)]
                unit = "day" if interval == "daily" else "week"
                for window, box in ((20, sma20), (50, sma50)):
                    if box.value and len(closes) >= window:
                        series.append(
                            (f"SMA {window} ({unit}s)", moving_average(closes, window), SMA_COLORS[window], True)
                        )
                chart_dates, title = dates, f"{symbol} closing price"

            legend.controls = [legend_item(name, color) for name, _, color, _ in series]
            chart_box.content = ft.Column(
                [ft.Text(title, size=18, weight=ft.FontWeight.BOLD), legend, build_chart(chart_dates, series)],
                expand=True,
            )
            status.value, status.color = f"Showing {len(points)} {interval} data points.", ft.Colors.ON_SURFACE_VARIANT
        except (StockAPIError, RuntimeError) as e:
            status.value, status.color = str(e), ft.Colors.RED
        finally:
            spinner.visible = False
            page.update()

    symbol_input.on_submit = render
    compare_input.on_submit = render
    range_dropdown.on_select = render
    sma20.on_change = render
    sma50.on_change = render

    page.add(
        ft.Column(
            [
                ft.Text("Stock Market Visualizer", size=26, weight=ft.FontWeight.BOLD),
                ft.Row(
                    [
                        symbol_input,
                        compare_input,
                        range_dropdown,
                        ft.FilledButton("Get data", on_click=render),
                        spinner,
                    ],
                    wrap=True,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Row([sma20, sma50]),
                status,
                stats_row,
                chart_box,
            ],
            spacing=14,
            expand=True,
        )
    )


if __name__ == "__main__":
    ft.run(main)
