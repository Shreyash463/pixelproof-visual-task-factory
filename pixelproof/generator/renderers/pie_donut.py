"""Deterministic pie and donut chart renderer."""

from __future__ import annotations

from pixelproof.constants import (
    BACKGROUND_COLOR,
    DISTINCT_PALETTE,
    MUTED_TEXT_COLOR,
    SIMILAR_PALETTE,
    TEXT_COLOR,
    ChallengeType,
)
from pixelproof.generator.renderers.base import (
    create_deterministic_figure,
    figure_to_png_bytes,
)
from pixelproof.models import ChartSpec


def render_pie_donut(spec: ChartSpec) -> bytes:
    """Render a pie or donut chart with unique slice colors for pixel area verification."""
    fig, ax = create_deterministic_figure()
    ax.set_facecolor(BACKGROUND_COLOR)

    opts = spec.render_options
    palette = (
        SIMILAR_PALETTE
        if ChallengeType.SIMILAR_COLORS in spec.active_challenges
        else DISTINCT_PALETTE
    )
    n_slices = len(spec.categories)
    slice_colors = list(palette[:n_slices])
    values = spec.series[0].values

    if opts.legend_position == "bottom_outside":
        fig.subplots_adjust(left=0.14, right=0.86, top=0.82, bottom=0.22)
    else:
        fig.subplots_adjust(left=0.04, right=0.66, top=0.84, bottom=0.08)

    fig.suptitle(
        spec.display_title,
        x=0.5,
        y=0.955,
        fontsize=13.5,
        fontweight="bold",
        color=TEXT_COLOR,
    )
    if opts.misleading_callout:
        fig.text(
            0.5,
            0.895,
            opts.misleading_callout,
            ha="center",
            va="center",
            fontsize=9.5,
            style="italic",
            color="#9A3412",
            bbox={
                "boxstyle": "round,pad=0.35",
                "facecolor": "#FFF7ED",
                "edgecolor": "#FB923C",
                "linewidth": 1.0,
            },
        )
    else:
        fig.text(
            0.5,
            0.905,
            f"{spec.domain} Breakdown  |  Units: {spec.units}",
            ha="center",
            va="center",
            fontsize=9.0,
            color=MUTED_TEXT_COLOR,
        )

    wedgeprops = {"width": 0.48, "edgecolor": "none"} if opts.is_donut else {"edgecolor": "none"}
    autopct = "%1.0f%%" if opts.show_data_labels else None

    pie_out = ax.pie(
        values,
        labels=None,
        colors=slice_colors,
        autopct=autopct,
        pctdistance=0.72 if opts.is_donut else 0.62,
        startangle=90,
        counterclock=False,
        wedgeprops=wedgeprops,
        textprops={"color": "#FFFFFF", "fontsize": 9.5, "fontweight": "bold"},
    )
    wedges = pie_out[0]
    ax.axis("equal")

    if opts.legend_position == "bottom_outside":
        fig.legend(
            wedges,
            spec.categories,
            loc="lower center",
            bbox_to_anchor=(0.5, 0.02),
            ncol=min(3, n_slices),
            frameon=True,
            facecolor="#FFFFFF",
            edgecolor="#D1D5DB",
            fontsize=9.0,
        )
    else:
        ax.legend(
            wedges,
            spec.categories,
            title=spec.x_label,
            loc="center left",
            bbox_to_anchor=(1.02, 0.5),
            frameon=True,
            facecolor="#FFFFFF",
            edgecolor="#D1D5DB",
            fontsize=9.2,
        )

    return figure_to_png_bytes(fig, spec)
