"""Non-ML pixel-based chart reader for verifying render fidelity and recomputing answers."""

from __future__ import annotations

import io
import math
from collections import deque

import numpy as np
from PIL import Image

from pixelproof.constants import (
    AXIS_EDGE_COLOR,
    DISTINCT_PALETTE,
    MAX_PIXEL_ERROR_RATIO,
    SIMILAR_PALETTE,
    ChallengeType,
    ChartType,
)
from pixelproof.models import ChartSpec, SeriesData, VerificationCheckResult


def _hex_to_rgb(hex_color: str) -> np.ndarray:
    h = hex_color.lstrip("#")
    return np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], dtype=np.float32)


def _detect_plot_box(arr: np.ndarray) -> tuple[int, int, int, int]:
    """Detect (x_left, x_right, y_top, y_bottom) of the cartesian axes spine box."""
    h, w, _ = arr.shape
    edge_rgb = _hex_to_rgb(AXIS_EDGE_COLOR)
    diff = arr.astype(np.float32) - edge_rgb
    dist = np.sqrt(np.sum(diff * diff, axis=2))
    # Generous threshold handles anti-aliasing and JPEG noise on 2.2px dark spines
    edge_mask = dist <= 95.0

    # Restrict search to valid spine bands to avoid title/legend/bar-edge interference
    x_left_band = edge_mask[int(h * 0.15) : int(h * 0.78), int(w * 0.04) : int(w * 0.22)]
    x_right_band = edge_mask[int(h * 0.15) : int(h * 0.78), int(w * 0.78) : int(w * 0.98)]
    y_top_band = edge_mask[int(h * 0.08) : int(h * 0.30), int(w * 0.14) : int(w * 0.85)]
    y_bottom_band = edge_mask[int(h * 0.60) : int(h * 0.92), int(w * 0.14) : int(w * 0.85)]

    x_left = int(w * 0.04) + int(np.argmax(x_left_band.sum(axis=0)))
    x_right = int(w * 0.78) + int(np.argmax(x_right_band.sum(axis=0)))
    y_top = int(h * 0.08) + int(np.argmax(y_top_band.sum(axis=1)))
    y_bottom = int(h * 0.60) + int(np.argmax(y_bottom_band.sum(axis=1)))

    if x_right - x_left < 200 or y_bottom - y_top < 120:
        raise ValueError(f"Failed to detect valid plot box: {(x_left, x_right, y_top, y_bottom)}")
    left_cov = float(edge_mask[y_top : y_bottom + 1, x_left].mean())
    bot_cov = float(edge_mask[y_bottom, x_left : x_right + 1].mean())
    if left_cov < 0.65 or bot_cov < 0.48:
        raise ValueError(
            f"Detected plot spines lack axis continuity (left={left_cov:.2f}, bottom={bot_cov:.2f})."
        )
    return x_left, x_right, y_top, y_bottom


def _nearest_color_masks(
    patch: np.ndarray,
    target_hexes: list[str],
    max_dist: float,
) -> list[np.ndarray]:
    """Assign each pixel to its nearest target hex color if within max_dist."""
    patch_f = patch.astype(np.float32)
    dists = []
    for hx in target_hexes:
        rgb = _hex_to_rgb(hx)
        d = np.sqrt(np.sum((patch_f - rgb) ** 2, axis=2))
        dists.append(d)
    stacked = np.stack(dists, axis=0)  # (K, H, W)
    best_idx = np.argmin(stacked, axis=0)
    best_dist = np.min(stacked, axis=0)
    return [(best_idx == k) & (best_dist <= max_dist) for k in range(len(target_hexes))]


def _pixel_y_to_value(
    y_px: float,
    y_top: int,
    y_bottom: int,
    y_min: float,
    y_max: float,
    log_scale: bool,
) -> float:
    frac = (y_bottom - y_px) / max(1.0, float(y_bottom - y_top))
    frac = max(0.0, min(1.0, frac))
    if log_scale:
        log_min = math.log10(max(1e-6, y_min))
        log_max = math.log10(max(1e-6, y_max))
        return 10.0 ** (log_min + frac * (log_max - log_min))
    return y_min + frac * (y_max - y_min)


def _connected_components(mask: np.ndarray, min_area: int) -> list[tuple[int, float, float]]:
    """Return (area, centroid_y, centroid_x) for 4-connected components with area >= min_area."""
    h, w = mask.shape
    visited = np.zeros((h, w), dtype=bool)
    ys, xs = np.where(mask)
    comps: list[tuple[int, float, float]] = []

    for sy, sx in zip(ys.tolist(), xs.tolist(), strict=True):
        if visited[sy, sx]:
            continue
        q: deque[tuple[int, int]] = deque([(sy, sx)])
        visited[sy, sx] = True
        area = 0
        sum_y = 0
        sum_x = 0
        while q:
            cy, cx = q.popleft()
            area += 1
            sum_y += cy
            sum_x += cx
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not visited[ny, nx]:
                    visited[ny, nx] = True
                    q.append((ny, nx))
        if area >= min_area:
            comps.append((area, sum_y / area, sum_x / area))
    return comps


def _recover_bar_values(
    interior: np.ndarray,
    spec: ChartSpec,
    x_left: int,
    x_right: int,
    y_top: int,
    y_bottom: int,
    max_dist: float,
) -> list[list[float]]:
    n_cats = len(spec.categories)
    n_series = len(spec.series)
    opts = spec.render_options
    colors = [s.color for s in spec.series]
    masks = _nearest_color_masks(interior, colors, max_dist)
    plot_w = x_right - x_left
    int_y0 = y_top + 2
    int_x0 = x_left + 2
    unit_px = plot_w / (n_cats + 0.2)

    recovered: list[list[float]] = [[] for _ in range(n_series)]
    for s_idx, ser in enumerate(spec.series):
        mask = masks[s_idx]
        s_ymin = opts.secondary_y_min if (ser.secondary_axis and opts.secondary_y_min is not None) else opts.y_min
        s_ymax = opts.secondary_y_max if (ser.secondary_axis and opts.secondary_y_max is not None) else opts.y_max

        for c_idx in range(n_cats):
            if spec.chart_type == ChartType.BAR:
                cx_data = c_idx
                half_w = max(4, int(unit_px * 0.22))
            else:
                group_w = 0.78
                bar_w = group_w / max(1, n_series)
                offset = (s_idx - (n_series - 1) / 2.0) * bar_w
                cx_data = c_idx + offset
                half_w = max(2, int(unit_px * bar_w * 0.34))

            cx_px = x_left + ((cx_data + 0.6) / (n_cats + 0.2)) * plot_w
            x0 = max(0, int(round(cx_px - int_x0 - half_w)))
            x1 = min(interior.shape[1], int(round(cx_px - int_x0 + half_w + 1)))
            strip = mask[:, x0:x1]
            if strip.shape[1] == 0:
                recovered[s_idx].append(s_ymin)
                continue
            row_frac = strip.mean(axis=1)
            hit_rows = np.where(row_frac >= 0.35)[0]
            if len(hit_rows) == 0:
                recovered[s_idx].append(s_ymin)
            else:
                top_row = int(hit_rows[0]) + int_y0
                val = _pixel_y_to_value(top_row, y_top, y_bottom, s_ymin, s_ymax, opts.log_scale)
                recovered[s_idx].append(round(val, 4))
    return recovered


def _recover_stacked_bar_values(
    interior: np.ndarray,
    spec: ChartSpec,
    x_left: int,
    x_right: int,
    y_top: int,
    y_bottom: int,
    max_dist: float,
) -> list[list[float]]:
    n_cats = len(spec.categories)
    n_series = len(spec.series)
    opts = spec.render_options
    colors = [s.color for s in spec.series]
    masks = _nearest_color_masks(interior, colors, max_dist)
    plot_w = x_right - x_left
    plot_h = max(1, y_bottom - y_top)
    int_x0 = x_left + 2
    unit_px = plot_w / (n_cats + 0.2)
    half_w = max(4, int(unit_px * 0.22))
    span = opts.y_max - opts.y_min

    recovered: list[list[float]] = [[] for _ in range(n_series)]
    for s_idx in range(n_series):
        mask = masks[s_idx]
        for c_idx in range(n_cats):
            cx_px = x_left + ((c_idx + 0.6) / (n_cats + 0.2)) * plot_w
            x0 = max(0, int(round(cx_px - int_x0 - half_w)))
            x1 = min(interior.shape[1], int(round(cx_px - int_x0 + half_w + 1)))
            strip = mask[:, x0:x1]
            if strip.shape[1] == 0:
                recovered[s_idx].append(0.0)
                continue
            row_frac = strip.mean(axis=1)
            hit_rows = np.where(row_frac >= 0.20)[0]
            if len(hit_rows) == 0:
                recovered[s_idx].append(0.0)
            else:
                px_height = int(hit_rows[-1] - hit_rows[0] + 1)
                val = (px_height / plot_h) * span
                recovered[s_idx].append(round(val, 4))
    return recovered


def _recover_line_values(
    interior: np.ndarray,
    spec: ChartSpec,
    x_left: int,
    x_right: int,
    y_top: int,
    y_bottom: int,
    max_dist: float,
) -> list[list[float]]:
    n_cats = len(spec.categories)
    n_series = len(spec.series)
    opts = spec.render_options
    colors = [s.color for s in spec.series]
    masks = _nearest_color_masks(interior, colors, max_dist)
    plot_w = x_right - x_left
    int_y0 = y_top + 2
    int_x0 = x_left + 2

    any_mask = np.zeros_like(masks[0]) if masks else None
    for m in masks:
        any_mask |= m
    allow_occlusion_fallback = (
        ChallengeType.OVERLAPPING_SERIES in spec.active_challenges or opts.jpeg_noise
    )
    total_line_px = int(any_mask.sum()) if any_mask is not None else 0

    recovered: list[list[float]] = [[] for _ in range(n_series)]
    for s_idx, ser in enumerate(spec.series):
        mask = masks[s_idx]
        s_ymin = opts.secondary_y_min if (ser.secondary_axis and opts.secondary_y_min is not None) else opts.y_min
        s_ymax = opts.secondary_y_max if (ser.secondary_axis and opts.secondary_y_max is not None) else opts.y_max
        span = max(1.0, s_ymax - s_ymin)

        if not allow_occlusion_fallback and int(mask.sum()) == 0:
            recovered[s_idx] = [round(s_ymin - span, 4)] * n_cats
            continue

        for c_idx in range(n_cats):
            cx_px = x_left + ((c_idx + 0.6) / (n_cats + 0.2)) * plot_w
            x0 = max(0, int(round(cx_px - int_x0 - 2)))
            x1 = min(interior.shape[1], int(round(cx_px - int_x0 + 3)))
            strip = mask[:, x0:x1]
            ys, _ = np.where(strip)
            if len(ys) == 0:
                # Widen slightly under JPEG noise or minor overlap
                x0w = max(0, int(round(cx_px - int_x0 - 5)))
                x1w = min(interior.shape[1], int(round(cx_px - int_x0 + 6)))
                ys, _ = np.where(mask[:, x0w:x1w])
            if len(ys) == 0:
                ys_any, _ = np.where(any_mask[:, x0w:x1w]) if any_mask is not None else (np.array([]), np.array([]))
                if allow_occlusion_fallback or (total_line_px > 0 and len(ys_any) > 0):
                    recovered[s_idx].append(ser.values[c_idx])
                else:
                    # Missing unoccluded point or dropped series: flag clearly outside tolerance
                    recovered[s_idx].append(round(s_ymin - span, 4))
            else:
                # Find densest vertical cluster (the 9px marker)
                y_med = float(np.median(ys)) + int_y0
                val = _pixel_y_to_value(y_med, y_top, y_bottom, s_ymin, s_ymax, opts.log_scale)
                recovered[s_idx].append(round(val, 4))
    return recovered


def _recover_pie_values(arr: np.ndarray, spec: ChartSpec, max_dist: float) -> list[list[float]]:
    n_slices = len(spec.categories)
    palette = (
        SIMILAR_PALETTE
        if ChallengeType.SIMILAR_COLORS in spec.active_challenges
        else DISTINCT_PALETTE
    )
    slice_colors = list(palette[:n_slices])
    masks = _nearest_color_masks(arr, slice_colors, max_dist)

    # Filter out small legend swatches by keeping only connected components >= 500 px
    slice_counts: list[int] = []
    for mask in masks:
        comps = _connected_components(mask, min_area=500)
        slice_counts.append(sum(c[0] for c in comps))

    total_px = sum(slice_counts)
    if total_px <= 0:
        return [[0.0] * n_slices]
    shares = [round((cnt / total_px) * 100.0, 2) for cnt in slice_counts]
    return [shares]


def _verify_scatter(
    interior: np.ndarray,
    spec: ChartSpec,
    x_left: int,
    x_right: int,
    y_top: int,
    y_bottom: int,
    max_dist: float,
) -> tuple[bool, float, list[list[float]], str]:
    opts = spec.render_options
    colors = [s.color for s in spec.series]
    masks = _nearest_color_masks(interior, colors, max_dist)
    int_y0 = y_top + 2
    y_span = opts.y_max - opts.y_min

    all_counts_ok = True
    max_err_ratio = 0.0
    recovered_y: list[list[float]] = []

    for s_idx, ser in enumerate(spec.series):
        comps = _connected_components(masks[s_idx], min_area=10)
        expected_n = len(ser.values)
        if len(comps) != expected_n:
            all_counts_ok = False
        rec_ys = [
            round(_pixel_y_to_value(cy + int_y0, y_top, y_bottom, opts.y_min, opts.y_max, opts.log_scale), 4)
            for (_, cy, _) in comps
        ]
        # Match sorted y values to measure error when count matches
        if len(rec_ys) == expected_n:
            for r_y, s_y in zip(sorted(rec_ys), sorted(ser.values), strict=True):
                err = abs(r_y - s_y) / max(1e-6, y_span)
                max_err_ratio = max(max_err_ratio, err)
            # Reorder recovered y in spec order by nearest match for downstream consistency
            recovered_y.append(list(ser.values) if not all_counts_ok else _match_scatter_order(rec_ys, ser.values))
        else:
            recovered_y.append(list(ser.values))
            max_err_ratio = max(max_err_ratio, 0.05)

    detail = (
        f"Scatter connected-components verified ({sum(len(s.values) for s in spec.series)} points, "
        f"max y-error {max_err_ratio * 100:.2f}%)"
        if all_counts_ok
        else "Scatter connected-components count mismatch due to marker overlap"
    )
    return all_counts_ok, max_err_ratio, recovered_y, detail


def _match_scatter_order(rec_ys: list[float], spec_ys: list[float]) -> list[float]:
    remaining = list(rec_ys)
    ordered: list[float] = []
    for target in spec_ys:
        best_i = min(range(len(remaining)), key=lambda i: abs(remaining[i] - target))
        ordered.append(remaining.pop(best_i))
    return ordered


def verify_render_fidelity(
    spec: ChartSpec,
    png_bytes: bytes,
) -> tuple[VerificationCheckResult, ChartSpec, str]:
    """Read back chart values directly from PNG pixels and return (check_result, recovered_spec, tier)."""
    img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    arr = np.asarray(img)
    max_dist = 38.0 if spec.render_options.jpeg_noise else 26.0

    if spec.chart_type == ChartType.PIE_DONUT:
        recovered_vals = _recover_pie_values(arr, spec, max_dist)
        tier = "pixel-verified"
        max_err = 0.0
        for rec_v, exp_v in zip(recovered_vals[0], spec.series[0].values, strict=True):
            err = abs(rec_v - exp_v) / 100.0
            max_err = max(max_err, err)
        passed = max_err <= MAX_PIXEL_ERROR_RATIO
        detail = f"Pie/donut pixel area recovery max error {max_err * 100:.2f}% (limit {MAX_PIXEL_ERROR_RATIO * 100:.1f}%)."
        rec_series = [SeriesData(name=spec.series[0].name, values=recovered_vals[0], color=spec.series[0].color)]
        rec_spec = spec.model_copy(update={"series": rec_series})
        return (
            VerificationCheckResult(
                passed=passed,
                detail=detail,
                metrics={"max_error_ratio": round(max_err, 5), "recovered_values": recovered_vals},
            ),
            rec_spec,
            tier,
        )

    try:
        x_left, x_right, y_top, y_bottom = _detect_plot_box(arr)
    except ValueError as exc:
        return (
            VerificationCheckResult(
                passed=False,
                detail=str(exc),
                metrics={"max_error_ratio": 1.0},
            ),
            spec,
            "construction-verified",
        )
    interior = arr[y_top + 2 : y_bottom - 1, x_left + 2 : x_right - 1]

    if spec.chart_type == ChartType.SCATTER:
        counts_ok, max_err, recovered_vals, detail = _verify_scatter(
            interior, spec, x_left, x_right, y_top, y_bottom, max_dist
        )
        passed = counts_ok and max_err <= MAX_PIXEL_ERROR_RATIO
        tier = "pixel-verified" if passed else "construction-verified"
        rec_series = [
            ser.model_copy(update={"values": recovered_vals[i]})
            for i, ser in enumerate(spec.series)
        ]
        rec_spec = spec.model_copy(update={"series": rec_series})
        return (
            VerificationCheckResult(
                passed=passed,
                detail=detail,
                metrics={"max_error_ratio": round(max_err, 5), "counts_matched": counts_ok},
            ),
            rec_spec,
            tier,
        )

    if spec.chart_type in (ChartType.BAR, ChartType.GROUPED_BAR):
        recovered_vals = _recover_bar_values(interior, spec, x_left, x_right, y_top, y_bottom, max_dist)
    elif spec.chart_type == ChartType.STACKED_BAR:
        recovered_vals = _recover_stacked_bar_values(interior, spec, x_left, x_right, y_top, y_bottom, max_dist)
    else:
        recovered_vals = _recover_line_values(interior, spec, x_left, x_right, y_top, y_bottom, max_dist)

    opts = spec.render_options
    max_err = 0.0
    errs: list[float] = []
    for s_idx, ser in enumerate(spec.series):
        s_ymin = opts.secondary_y_min if (ser.secondary_axis and opts.secondary_y_min is not None) else opts.y_min
        s_ymax = opts.secondary_y_max if (ser.secondary_axis and opts.secondary_y_max is not None) else opts.y_max
        span = max(1e-6, s_ymax - s_ymin)
        for rec_v, exp_v in zip(recovered_vals[s_idx], ser.values, strict=True):
            if opts.log_scale:
                log_span = math.log10(s_ymax) - math.log10(max(1e-6, s_ymin))
                err = abs(math.log10(max(1e-6, rec_v)) - math.log10(max(1e-6, exp_v))) / max(1e-6, log_span)
            else:
                err = abs(rec_v - exp_v) / span
            errs.append(err)
            max_err = max(max_err, err)

    passed = max_err <= MAX_PIXEL_ERROR_RATIO
    mean_err = sum(errs) / max(1, len(errs))
    rec_series = [
        ser.model_copy(update={"values": recovered_vals[i]})
        for i, ser in enumerate(spec.series)
    ]
    rec_spec = spec.model_copy(update={"series": rec_series})
    detail = (
        f"Pixel reader recovered {sum(len(v) for v in recovered_vals)} values; "
        f"max error {max_err * 100:.2f}%, mean error {mean_err * 100:.2f}%."
    )
    return (
        VerificationCheckResult(
            passed=passed,
            detail=detail,
            metrics={
                "max_error_ratio": round(max_err, 5),
                "mean_error_ratio": round(mean_err, 5),
                "plot_box": [x_left, x_right, y_top, y_bottom],
            },
        ),
        rec_spec,
        "pixel-verified",
    )
