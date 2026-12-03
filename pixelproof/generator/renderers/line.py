"""Deterministic multi-series line chart renderer."""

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


def render_line(spec: ChartSpec) -> bytes:
    """Render a multi-series line chart with solid circular markers for pixel calibration."""
    fig, ax = create_deterministic_figure()
    sec_ax = configure_cartesian_axes(fig, ax, spec)

    n_cats = len(spec.categories)
    xs = list(range(n_cats))

    for s_idx, ser in enumerate(spec.series):
        target_ax = sec_ax if (ser.secondary_axis and sec_ax is not None) else ax
        target_ax.plot(
            xs,
            ser.values,
            color=ser.color,
            linewidth=2.4,
            marker="o",
            markersize=10.0,
            markerfacecolor=ser.color,
            markeredgecolor=ser.color,
            markeredgewidth=0.0,
            label=ser.name,
            zorder=4,
        )
        if spec.render_options.show_data_labels:
            y_offset = 7 if s_idx % 2 == 0 else -12
            va = "bottom" if y_offset > 0 else "top"
            for x_val, y_val in zip(xs, ser.values, strict=True):
                target_ax.annotate(
                    format_value_label(y_val),
                    xy=(x_val, y_val),
                    xytext=(0, y_offset),
                    textcoords="offset points",
                    ha="center",
                    va=va,
                    fontsize=7.6 if n_cats >= 10 else 8.2,
                    fontweight="bold",
                    color=TEXT_COLOR,
                    zorder=5,
                )

    place_legend(fig, ax, spec, sec_ax=sec_ax)
    return figure_to_png_bytes(fig, spec)
