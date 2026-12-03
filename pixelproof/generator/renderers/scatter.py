"""Deterministic scatter plot renderer."""

from __future__ import annotations

import matplotlib.ticker as mticker

from pixelproof.constants import TEXT_COLOR
from pixelproof.generator.renderers.base import (
    configure_cartesian_axes,
    create_deterministic_figure,
    figure_to_png_bytes,
    format_value_label,
    place_legend,
)
from pixelproof.models import ChartSpec


def render_scatter(spec: ChartSpec) -> bytes:
    """Render a multi-series scatter plot with separated solid markers."""
    fig, ax = create_deterministic_figure()
    configure_cartesian_axes(fig, ax, spec)

    all_x = [x for ser in spec.series for x in (ser.x_values or [])]
    if all_x:
        xmin, xmax = min(all_x), max(all_x)
        pad = max(5.0, (xmax - xmin) * 0.14)
        ax.set_xlim(xmin - pad, xmax + pad)
        ax.xaxis.set_major_locator(mticker.MaxNLocator(6))

    for s_idx, ser in enumerate(spec.series):
        xs = ser.x_values or list(range(len(ser.values)))
        ax.scatter(
            xs,
            ser.values,
            s=115,
            color=ser.color,
            edgecolors="none",
            label=ser.name,
            zorder=4,
        )
        if spec.render_options.show_data_labels:
            y_offset = 6 if s_idx == 0 else -11
            va = "bottom" if y_offset > 0 else "top"
            for xv, yv in zip(xs, ser.values, strict=True):
                ax.annotate(
                    format_value_label(yv),
                    xy=(xv, yv),
                    xytext=(0, y_offset),
                    textcoords="offset points",
                    ha="center",
                    va=va,
                    fontsize=7.4,
                    fontweight="bold",
                    color=TEXT_COLOR,
                    zorder=5,
                )

    place_legend(fig, ax, spec)
    return figure_to_png_bytes(fig, spec)
