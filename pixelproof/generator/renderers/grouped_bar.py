"""Deterministic grouped multi-series bar chart renderer."""

from __future__ import annotations

from pixelproof.constants import TEXT_COLOR
from pixelproof.generator.renderers.base import (
    configure_cartesian_axes,
    create_deterministic_figure,
    figure_to_png_bytes,
    format_value_label,
    place_legend,
)
from pixelproof.models import ChartSpec


def render_grouped_bar(spec: ChartSpec) -> bytes:
    """Render a grouped bar chart from ChartSpec."""
    fig, ax = create_deterministic_figure()
    configure_cartesian_axes(fig, ax, spec)

    n_cats = len(spec.categories)
    n_series = len(spec.series)
    group_width = 0.78
    bar_w = group_width / max(1, n_series)
    base_x = list(range(n_cats))

    for s_idx, ser in enumerate(spec.series):
        offset = (s_idx - (n_series - 1) / 2.0) * bar_w
        xs = [x + offset for x in base_x]
        bars = ax.bar(
            xs,
            ser.values,
            width=bar_w * 0.92,
            color=ser.color,
            label=ser.name,
            edgecolor="none",
            zorder=3,
        )
        if spec.render_options.show_data_labels:
            lbl_size = 6.8 if (n_cats >= 10 or n_series >= 3) else 7.8
            for bar, val in zip(bars, ser.values, strict=True):
                ax.annotate(
                    format_value_label(val),
                    xy=(bar.get_x() + bar.get_width() / 2.0, bar.get_height()),
                    xytext=(0, 2),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=lbl_size,
                    fontweight="bold",
                    color=TEXT_COLOR,
                    zorder=5,
                )

    place_legend(fig, ax, spec)
    return figure_to_png_bytes(fig, spec)
