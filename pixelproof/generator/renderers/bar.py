"""Deterministic single-series vertical bar chart renderer."""

from __future__ import annotations

from pixelproof.constants import TEXT_COLOR
from pixelproof.generator.renderers.base import (
    configure_cartesian_axes,
    create_deterministic_figure,
    figure_to_png_bytes,
    format_value_label,
)
from pixelproof.models import ChartSpec


def render_bar(spec: ChartSpec) -> bytes:
    """Render a vertical bar chart from ChartSpec."""
    fig, ax = create_deterministic_figure()
    configure_cartesian_axes(fig, ax, spec)

    series = spec.series[0]
    x_pos = list(range(len(spec.categories)))
    bar_width = 0.56 if len(x_pos) < 10 else 0.62
    bars = ax.bar(
        x_pos,
        series.values,
        width=bar_width,
        color=series.color,
        edgecolor="none",
        zorder=3,
    )

    if spec.render_options.show_data_labels:
        for bar, val in zip(bars, series.values, strict=True):
            ax.annotate(
                format_value_label(val),
                xy=(bar.get_x() + bar.get_width() / 2.0, bar.get_height()),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7.8 if len(x_pos) >= 10 else 8.8,
                fontweight="bold",
                color=TEXT_COLOR,
                zorder=5,
            )

    return figure_to_png_bytes(fig, spec)
