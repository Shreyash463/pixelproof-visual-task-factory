"""Deterministic matplotlib chart renderers (one module per chart type)."""

from pixelproof.generator.renderers.bar import render_bar
from pixelproof.generator.renderers.base import render_chart_to_bytes, render_chart_to_file
from pixelproof.generator.renderers.grouped_bar import render_grouped_bar
from pixelproof.generator.renderers.line import render_line
from pixelproof.generator.renderers.pie_donut import render_pie_donut
from pixelproof.generator.renderers.scatter import render_scatter
from pixelproof.generator.renderers.stacked_bar import render_stacked_bar

__all__ = [
    "render_bar",
    "render_chart_to_bytes",
    "render_chart_to_file",
    "render_grouped_bar",
    "render_line",
    "render_pie_donut",
    "render_scatter",
    "render_stacked_bar",
]
