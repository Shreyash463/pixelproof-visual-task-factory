"""Shared deterministic matplotlib setup, styling, challenge decorators, and PNG export."""

from __future__ import annotations

import io
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from PIL import Image

from pixelproof.constants import (
    AXIS_EDGE_COLOR,
    BACKGROUND_COLOR,
    FIGURE_DPI,
    FIGURE_SIZE_INCHES,
    FONT_FAMILY,
    GRID_COLOR,
    MUTED_TEXT_COLOR,
    PLOT_BG_COLOR,
    REF_LINE_COLOR,
    TEXT_COLOR,
    ChartType,
)
from pixelproof.generator.challenges import apply_post_render_degradation
from pixelproof.models import ChartSpec


def create_deterministic_figure() -> tuple[Figure, Axes]:
    """Create a fresh Agg figure and primary axes with deterministic styling."""
    plt.rcParams.update({
        "font.family": FONT_FAMILY,
        "font.size": 10,
        "axes.edgecolor": AXIS_EDGE_COLOR,
        "axes.linewidth": 1.6,
        "text.color": TEXT_COLOR,
        "axes.labelcolor": TEXT_COLOR,
        "xtick.color": TEXT_COLOR,
        "ytick.color": TEXT_COLOR,
        "savefig.facecolor": BACKGROUND_COLOR,
        "figure.facecolor": BACKGROUND_COLOR,
        "path.simplify": False,
    })
    fig = Figure(figsize=FIGURE_SIZE_INCHES, dpi=FIGURE_DPI, facecolor=BACKGROUND_COLOR)
    ax = fig.add_subplot(111)
    ax.set_facecolor(PLOT_BG_COLOR)
    return fig, ax


def configure_cartesian_axes(fig: Figure, ax: Axes, spec: ChartSpec) -> Axes | None:
    """Apply title, labels, ticks, grids, reference lines, and legend positioning."""
    opts = spec.render_options
    n_cats = len(spec.categories)

    # Set clean deterministic margins leaving room for titles, callouts, rotated labels, and far legend
    bottom = 0.28 if opts.legend_position == "bottom_outside" else (0.20 if opts.x_label_rotation > 0 else 0.14)
    top = 0.80 if opts.misleading_callout else 0.86
    right = 0.88 if spec.secondary_y_label else 0.95
    left = 0.10
    fig.subplots_adjust(left=left, right=right, top=top, bottom=bottom)

    # Titles and misleading callout banner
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
            f"{spec.domain} Report  |  Units: {spec.units}",
            ha="center",
            va="center",
            fontsize=9.0,
            color=MUTED_TEXT_COLOR,
        )

    # Spines crisp on all 4 sides so pixel reader detects exact plot box
    for side in ("top", "right", "bottom", "left"):
        ax.spines[side].set_visible(True)
        ax.spines[side].set_color(AXIS_EDGE_COLOR)
        ax.spines[side].set_linewidth(2.2)

    ax.set_xlabel(spec.x_label, fontsize=10.5, fontweight="bold", labelpad=8)
    ax.set_ylabel(spec.y_label, fontsize=10.5, fontweight="bold", labelpad=8)

    # Y scale and ticks
    if opts.log_scale:
        ax.set_yscale("log")
        ax.set_ylim(opts.y_min, opts.y_max)
        ax.yaxis.set_major_locator(mticker.LogLocator(base=10.0, numticks=6))
        ax.yaxis.set_minor_locator(mticker.LogLocator(base=10.0, subs=(2, 3, 4, 5, 6, 7, 8, 9), numticks=12))
    else:
        ax.set_ylim(opts.y_min, opts.y_max)
        ax.yaxis.set_major_locator(mticker.MultipleLocator(opts.y_major_step))
        ax.yaxis.set_minor_locator(mticker.MultipleLocator(opts.y_minor_step))

    if spec.chart_type != ChartType.SCATTER and n_cats > 0:
        ax.set_xlim(-0.6, n_cats - 0.4)
        ax.set_xticks(list(range(n_cats)))
        ha = "right" if opts.x_label_rotation > 0 else "center"
        tick_size = 8.2 if n_cats >= 11 else 9.2
        ax.set_xticklabels(
            spec.categories,
            rotation=opts.x_label_rotation,
            ha=ha,
            fontsize=tick_size,
        )

    # Gridlines (always behind data zorder=1)
    ax.set_axisbelow(True)
    if opts.dense_gridlines:
        ax.grid(True, which="major", axis="both", color="#9CA3AF", linestyle="-", linewidth=0.9, alpha=0.85, zorder=1)
        ax.grid(True, which="minor", axis="y", color="#CBD5E1", linestyle=":", linewidth=0.7, alpha=0.85, zorder=1)
    else:
        ax.grid(True, which="major", axis="y", color=GRID_COLOR, linestyle="--", linewidth=0.8, alpha=0.75, zorder=1)
        ax.grid(True, which="minor", axis="y", color="#E5E7EB", linestyle=":", linewidth=0.5, alpha=0.65, zorder=1)

    # Reference threshold line
    if opts.reference_threshold is not None:
        ax.axhline(
            opts.reference_threshold,
            color=REF_LINE_COLOR,
            linestyle="--",
            linewidth=1.8,
            zorder=4,
        )
        if opts.reference_label:
            ax.text(
                0.985,
                opts.reference_threshold,
                f" {opts.reference_label} ",
                transform=ax.get_yaxis_transform(),
                ha="right",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
                color=REF_LINE_COLOR,
                bbox={"boxstyle": "round,pad=0.18", "facecolor": "#FEF2F2", "edgecolor": REF_LINE_COLOR, "linewidth": 0.8},
                zorder=5,
            )

    # Optional secondary Y axis
    sec_ax: Axes | None = None
    if spec.secondary_y_label and opts.secondary_y_min is not None and opts.secondary_y_max is not None:
        sec_ax = ax.twinx()
        sec_ax.set_ylim(opts.secondary_y_min, opts.secondary_y_max)
        sec_ax.set_ylabel(spec.secondary_y_label, fontsize=10.0, fontweight="bold", color=spec.series[1].color)
        sec_ax.tick_params(axis="y", colors=spec.series[1].color)
        for side in ("top", "right", "bottom", "left"):
            sec_ax.spines[side].set_visible(False)

    return sec_ax


def place_legend(fig: Figure, ax: Axes, spec: ChartSpec, sec_ax: Axes | None = None) -> None:
    """Place legend outside the plot box so swatches never occlude chart data."""
    if len(spec.series) <= 1 and spec.chart_type != ChartType.PIE_DONUT:
        return
    handles, labels = ax.get_legend_handles_labels()
    if sec_ax is not None:
        h2, l2 = sec_ax.get_legend_handles_labels()
        handles.extend(h2)
        labels.extend(l2)
    if not handles:
        return

    opts = spec.render_options
    ncol = min(4, len(labels))
    if opts.legend_position == "bottom_outside":
        fig.legend(
            handles,
            labels,
            loc="lower center",
            bbox_to_anchor=(0.5, 0.015),
            ncol=ncol,
            frameon=True,
            facecolor="#FFFFFF",
            edgecolor="#D1D5DB",
            fontsize=8.8,
        )
    else:
        ax.legend(
            handles,
            labels,
            loc="lower right",
            bbox_to_anchor=(1.0, 1.015),
            ncol=ncol,
            frameon=True,
            facecolor="#FFFFFF",
            edgecolor="#D1D5DB",
            fontsize=8.6,
        )


def format_value_label(val: float) -> str:
    """Format numeric data label concisely."""
    if abs(val - round(val)) < 1e-6:
        return str(int(round(val)))
    return f"{val:.1f}"


def figure_to_png_bytes(fig: Figure, spec: ChartSpec) -> bytes:
    """Rasterize figure to RGB PNG bytes, applying post-render noise if active."""
    raw_buf = io.BytesIO()
    fig.savefig(raw_buf, format="png", dpi=spec.render_options.dpi, facecolor=BACKGROUND_COLOR)
    plt.close(fig)
    raw_buf.seek(0)

    img = Image.open(raw_buf).convert("RGB")
    if spec.render_options.jpeg_noise:
        img = apply_post_render_degradation(img)

    quantized = img.quantize(colors=128, dither=Image.Dither.NONE)
    out_buf = io.BytesIO()
    quantized.save(out_buf, format="PNG", optimize=True)
    return out_buf.getvalue()


def render_chart_to_bytes(spec: ChartSpec) -> bytes:
    """Dispatch ChartSpec to the matching chart renderer and return PNG bytes."""
    from pixelproof.generator.renderers.bar import render_bar
    from pixelproof.generator.renderers.grouped_bar import render_grouped_bar
    from pixelproof.generator.renderers.line import render_line
    from pixelproof.generator.renderers.pie_donut import render_pie_donut
    from pixelproof.generator.renderers.scatter import render_scatter
    from pixelproof.generator.renderers.stacked_bar import render_stacked_bar

    dispatch = {
        ChartType.BAR: render_bar,
        ChartType.GROUPED_BAR: render_grouped_bar,
        ChartType.STACKED_BAR: render_stacked_bar,
        ChartType.LINE: render_line,
        ChartType.PIE_DONUT: render_pie_donut,
        ChartType.SCATTER: render_scatter,
    }
    return dispatch[spec.chart_type](spec)


def render_chart_to_file(spec: ChartSpec, output_path: Path) -> Path:
    """Render ChartSpec to disk as an optimized PNG file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    png_bytes = render_chart_to_bytes(spec)
    output_path.write_bytes(png_bytes)
    return output_path
