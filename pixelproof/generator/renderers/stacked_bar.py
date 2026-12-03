"""Deterministic stacked bar chart renderer."""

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


def render_stacked_bar(spec: ChartSpec) -> bytes:
    """Render a stacked bar chart from ChartSpec."""
    fig, ax = create_deterministic_figure()
    configure_cartesian_axes(fig, ax, spec)

    n_cats = len(spec.categories)
    base_x = list(range(n_cats))
    bottoms = [0.0] * n_cats
    bar_width = 0.56 if n_cats < 10 else 0.62

    for ser in spec.series:
        ax.bar(
            base_x,
            ser.values,
            width=bar_width,
            bottom=bottoms,
            color=ser.color,
            label=ser.name,
            edgecolor="none",
            zorder=3,
        )
        if spec.render_options.show_data_labels:
            for i, val in enumerate(ser.values):
                cy = bottoms[i] + val / 2.0
                ax.text(
                    base_x[i],
                    cy,
                    format_value_label(val),
                    ha="center",
                    va="center",
                    fontsize=7.2 if n_cats >= 10 else 8.0,
                    fontweight="bold",
                    color="#FFFFFF",
                    zorder=5,
                )
        bottoms = [b + v for b, v in zip(bottoms, ser.values, strict=True)]

    if spec.render_options.show_data_labels:
        for i, tot in enumerate(bottoms):
            ax.annotate(
                format_value_label(tot),
                xy=(base_x[i], tot),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=7.6 if n_cats >= 10 else 8.4,
                fontweight="bold",
                color=TEXT_COLOR,
                zorder=5,
            )

    place_legend(fig, ax, spec)
    return figure_to_png_bytes(fig, spec)
