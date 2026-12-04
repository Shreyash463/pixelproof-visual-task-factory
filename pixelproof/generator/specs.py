"""Deterministic ChartSpec synthesis and stratified dataset planning."""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass

from pixelproof.constants import (
    DEFAULT_MASTER_SEED,
    DEFAULT_TARGET_TASKS,
    HARD_MASTER_SEED,
    HARD_SPLIT_TARGET_TASKS,
    PIE_MIN_DIFF_PCT,
    PIE_MIN_SHARE_PCT,
    ChallengeType,
    ChartType,
    Difficulty,
    QuestionType,
)
from pixelproof.generator.challenges import (
    apply_challenge_render_options,
    get_palette,
    select_challenges,
)
from pixelproof.generator.themes import THEMES, ChartTheme
from pixelproof.models import ChartSpec, RenderOptions, SeriesData
from pixelproof.questions.answers import derive_query_plan
from pixelproof.questions.types import (
    CHART_QUESTION_COMPATIBILITY,
    challenge_count_for_difficulty,
    valid_difficulties_for_question,
)


@dataclass(frozen=True)
class TaskSlot:
    """One stratified slot in the dataset generation schedule."""

    index: int
    seed: int
    chart_type: ChartType
    question_type: QuestionType
    difficulty: Difficulty


def compute_spec_hash(spec: ChartSpec) -> str:
    """Compute canonical SHA-256 digest of a ChartSpec excluding spec_hash itself."""
    copy_spec = spec.model_copy(update={"spec_hash": ""})
    payload = copy_spec.model_dump_json()
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def build_stratified_plan(
    master_seed: int = DEFAULT_MASTER_SEED,
    target_count: int = DEFAULT_TARGET_TASKS,
) -> list[TaskSlot]:
    """Create a deterministic stratified list of (chart_type, question_type, difficulty) slots."""
    valid_cells: list[tuple[ChartType, QuestionType, Difficulty]] = []
    for ct in ChartType:
        for qt in CHART_QUESTION_COMPATIBILITY[ct]:
            for diff in valid_difficulties_for_question(qt):
                valid_cells.append((ct, qt, diff))

    rng = random.Random(master_seed)
    slots: list[TaskSlot] = []
    idx = 0
    # First cover every single valid cell at least once
    shuffled_cells = list(valid_cells)
    rng.shuffle(shuffled_cells)
    for ct, qt, diff in shuffled_cells:
        if len(slots) >= target_count:
            break
        seed = (master_seed + idx * 7919 + 104729) & 0x7FFFFFFF
        slots.append(TaskSlot(index=idx, seed=seed, chart_type=ct, question_type=qt, difficulty=diff))
        idx += 1

    # Fill remaining slots balanced across chart types and difficulties
    while len(slots) < target_count:
        batch = list(valid_cells)
        rng.shuffle(batch)
        for ct, qt, diff in batch:
            if len(slots) >= target_count:
                break
            seed = (master_seed + idx * 7919 + 104729) & 0x7FFFFFFF
            slots.append(TaskSlot(index=idx, seed=seed, chart_type=ct, question_type=qt, difficulty=diff))
            idx += 1

    return slots


HARD_PREFERRED_QUESTIONS: tuple[QuestionType, ...] = (
    QuestionType.DIFFERENCE,
    QuestionType.RATIO_OR_PERCENT_CHANGE,
    QuestionType.RANK_K,
    QuestionType.COUNT_ABOVE_THRESHOLD,
    QuestionType.SUM_OR_TOTAL,
    QuestionType.LARGEST_CHANGE_BETWEEN_PERIODS,
    QuestionType.SHARE_OF_TOTAL,
    QuestionType.TREND_DIRECTION,
    QuestionType.COMPARISON,
)


def build_hard_stratified_plan(
    master_seed: int = HARD_MASTER_SEED,
    target_count: int = HARD_SPLIT_TARGET_TASKS,
) -> list[TaskSlot]:
    """Create a stratified plan for the hard split prioritizing multi-step reasoning."""
    rng = random.Random(master_seed)
    slots: list[TaskSlot] = []
    idx = 0
    chart_types = list(ChartType)
    while len(slots) < target_count:
        for ct in chart_types:
            if len(slots) >= target_count:
                break
            compat = [qt for qt in CHART_QUESTION_COMPATIBILITY[ct] if qt in HARD_PREFERRED_QUESTIONS]
            if not compat:
                compat = list(CHART_QUESTION_COMPATIBILITY[ct])
            qt = compat[idx % len(compat)]
            if idx >= len(chart_types):
                qt = rng.choice(compat)
            seed = (master_seed + idx * 9973 + 204917) & 0x7FFFFFFF
            slots.append(TaskSlot(index=idx, seed=seed, chart_type=ct, question_type=qt, difficulty=Difficulty.HARD))
            idx += 1
    return slots


def _snap(val: float, step: float) -> float:
    return round(round(val / step) * step, 4)


def _generate_distinct_values(
    rng: random.Random,
    n: int,
    low: float,
    high: float,
    step: float,
    min_gap: float,
) -> list[float]:
    """Generate n distinct values snapped to step with minimum pairwise separation."""
    grid: list[float] = []
    cur = _snap(low, step)
    while cur <= high + 1e-6:
        grid.append(round(cur, 4))
        cur += step

    for _ in range(80):
        chosen: list[float] = []
        pool = list(grid)
        rng.shuffle(pool)
        for cand in pool:
            if all(abs(cand - existing) >= min_gap - 1e-6 for existing in chosen):
                chosen.append(cand)
            if len(chosen) == n:
                return chosen

    # Fallback: evenly spaced indices in grid
    if len(grid) >= n:
        indices = [round(i * (len(grid) - 1) / max(1, n - 1)) for i in range(n)]
        vals = [grid[i] for i in indices]
        rng.shuffle(vals)
        return vals
    return [round(low + i * step, 4) for i in range(n)]


def _generate_pie_shares(rng: random.Random, n: int) -> list[float]:
    """Generate n integer percentage shares summing to 100, each >= 5 and pairwise diff >= 4."""
    # Base pools known to sum to 100 with >= 4 gap and >= 5 min share
    presets: dict[int, list[list[int]]] = {
        4: [
            [42, 28, 19, 11],
            [38, 27, 21, 14],
            [45, 25, 18, 12],
            [36, 29, 20, 15],
        ],
        5: [
            [34, 25, 18, 14, 9],
            [32, 26, 19, 15, 8],
            [36, 24, 17, 13, 10],
            [31, 25, 20, 16, 8],
        ],
        6: [
            [29, 23, 18, 14, 10, 6],
            [30, 22, 17, 13, 11, 7],  # note 13-11=2 -> avoid!
            [31, 24, 17, 13, 9, 6],
            [28, 23, 19, 14, 10, 6],
            [32, 22, 18, 14, 9, 5],
        ],
    }
    valid_presets = [
        p for p in presets[n]
        if min(p) >= PIE_MIN_SHARE_PCT
        and all(abs(p[i] - p[j]) >= PIE_MIN_DIFF_PCT for i in range(n) for j in range(i + 1, n))
    ]
    base = list(rng.choice(valid_presets))
    rng.shuffle(base)
    return [float(x) for x in base]


def _generate_trend_values(
    rng: random.Random,
    n: int,
    low: float,
    high: float,
    step: float,
    trend_kind: str,
) -> list[float]:
    span = high - low
    if trend_kind == "increasing":
        raw = [low + (i / max(1, n - 1)) * span * 0.85 + rng.uniform(0, step * 0.4) for i in range(n)]
        vals = [_snap(v, step) for v in raw]
        for i in range(1, n):
            if vals[i] <= vals[i - 1]:
                vals[i] = round(vals[i - 1] + step, 4)
        return vals
    if trend_kind == "decreasing":
        raw = [high - (i / max(1, n - 1)) * span * 0.85 - rng.uniform(0, step * 0.4) for i in range(n)]
        vals = [_snap(v, step) for v in raw]
        for i in range(1, n):
            if vals[i] >= vals[i - 1]:
                vals[i] = round(vals[i - 1] - step, 4)
        return vals
    if trend_kind == "peak_mid":
        mid = max(1, n // 2)
        vals = [0.0] * n
        for i in range(mid + 1):
            frac = i / max(1, mid)
            vals[i] = _snap(low + step + frac * span * 0.72, step)
            if i > 0 and vals[i] <= vals[i - 1]:
                vals[i] = round(vals[i - 1] + step, 4)
        for i in range(mid + 1, n):
            frac = (i - mid) / max(1, n - 1 - mid)
            vals[i] = _snap(vals[mid] - frac * span * 0.65, step)
            if vals[i] >= vals[i - 1]:
                vals[i] = round(vals[i - 1] - step, 4)
        return vals
    # fluctuating with distinct values and clear up/down reversals
    vals = _generate_distinct_values(rng, n, low + step, high - step, step, min_gap=max(step, span * 0.05))
    # Force non-monotonicity
    if n >= 3 and all(vals[i] < vals[i + 1] for i in range(n - 1)) or n >= 3 and all(vals[i] > vals[i + 1] for i in range(n - 1)):
        vals[1], vals[2] = vals[2], vals[1]
    return vals


def _compute_clean_axis_bounds(
    all_values: list[float],
    theme: ChartTheme,
    challenges: list[ChallengeType],
    is_stacked: bool = False,
    stacked_totals: list[float] | None = None,
) -> tuple[float, float, float, float]:
    vals = stacked_totals if (is_stacked and stacked_totals) else all_values
    vmax = max(vals)
    vmin = min(vals)
    step = theme.step

    if ChallengeType.LOG_SCALE in challenges:
        return 10.0, 1000.0, 10.0, 100.0

    if ChallengeType.TRUNCATED_Y_AXIS in challenges and not is_stacked:
        y_min = _snap(max(step, vmin - step * 1.5), step)
        if y_min >= vmin:
            y_min = max(0.0, _snap(vmin - step, step))
    else:
        y_min = 0.0

    raw_span = max(step * 4, vmax - y_min)
    major_step = step * 2.0
    while raw_span / major_step > 7:
        major_step *= 2.0
    y_max = _snap(vmax + step * 1.5, major_step)
    if y_max <= vmax + step * 0.5:
        y_max += major_step
    return float(y_min), float(y_max), float(step), float(major_step)


def _pick_safe_threshold(
    values: list[float],
    y_min: float,
    y_max: float,
    step: float,
) -> float:
    span = y_max - y_min
    min_clearance = max(step * 0.45, span * 0.04)
    mid = sorted(values)[len(values) // 2]
    candidates = [
        _snap(mid + offset * step, step)
        for offset in (0.5, -0.5, 1.5, -1.5, 2.5, -2.5, 1.0, -1.0, 2.0, -2.0)
    ]
    for cand in candidates:
        if y_min + step * 0.5 < cand < y_max - step * 0.5 and all(
            abs(v - cand) >= min_clearance for v in values
        ):
            return round(cand, 4)
    # Fallback midpoint between two sorted values
    s = sorted(values)
    best_gap = -1.0
    best_mid = (y_min + y_max) / 2.0
    for i in range(len(s) - 1):
        g = s[i + 1] - s[i]
        if g > best_gap:
            best_gap = g
            best_mid = round((s[i] + s[i + 1]) / 2.0, 2)
    return best_mid


def _build_scatter_series(
    rng: random.Random,
    theme: ChartTheme,
    challenges: list[ChallengeType],
    question_type: QuestionType,
    palette: tuple[str, ...],
    n_series: int = 2,
    anti_leak_v2: bool = False,
) -> tuple[list[SeriesData], float, float, float, float]:
    n_pts = 8
    y_min = float(theme.value_min if ChallengeType.TRUNCATED_Y_AXIS in challenges else 0.0)
    y_max = float(theme.value_max + theme.step * 2)
    x_min = float(theme.scatter_x_min)
    x_max = float(theme.scatter_x_max)
    x_span = x_max - x_min
    y_span = y_max - y_min

    trend_mode = rng.choice(["positive", "negative", "mixed"]) if question_type == QuestionType.TREND_DIRECTION else "mixed"
    series_list: list[SeriesData] = []

    for s_idx in range(n_series):
        pts_x: list[float] = []
        pts_y: list[float] = []
        attempts = 0
        while len(pts_x) < n_pts and attempts < 600:
            attempts += 1
            raw_x = rng.uniform(x_min + 0.08 * x_span, x_max - 0.08 * x_span)
            cx = _snap(raw_x, theme.scatter_x_step)
            nx = (cx - x_min) / x_span
            if (s_idx == 0 or anti_leak_v2) and trend_mode == "positive":
                target_y = y_min + (0.15 + 0.7 * nx) * y_span + rng.uniform(-0.08, 0.08) * y_span
            elif (s_idx == 0 or anti_leak_v2) and trend_mode == "negative":
                target_y = y_min + (0.85 - 0.7 * nx) * y_span + rng.uniform(-0.08, 0.08) * y_span
            else:
                target_y = rng.uniform(y_min + 0.12 * y_span, y_max - 0.12 * y_span)
            cy = _snap(max(y_min + theme.step, min(y_max - theme.step, target_y)), theme.step)

            # Enforce pairwise separation within series so markers never merge in pixel reader
            too_close = False
            for ox, oy in zip(pts_x, pts_y, strict=True):
                dist = (((cx - ox) / x_span) ** 2 + ((cy - oy) / y_span) ** 2) ** 0.5
                if dist < 0.075:
                    too_close = True
                    break
            if not too_close and cy not in pts_y:
                pts_x.append(cx)
                pts_y.append(cy)

        # Guarantee minimum separation between series maxima/minima
        if s_idx > 0 and pts_y and series_list:
            max0 = max(series_list[0].values)
            min0 = min(series_list[0].values)
            if abs(max(pts_y) - max0) < 0.04 * y_span:
                pts_y[0] = _snap(min(y_max - theme.step, max0 + theme.step * 2), theme.step)
            if abs(min(pts_y) - min0) < 0.04 * y_span:
                pts_y[-1] = _snap(max(y_min + theme.step, min0 + theme.step * 2), theme.step)

        series_list.append(
            SeriesData(
                name=theme.series_names[s_idx],
                values=pts_y,
                x_values=pts_x,
                color=palette[s_idx],
            )
        )

    return series_list, y_min, y_max, theme.step, theme.step * 2.0


def generate_chart_spec(
    seed: int,
    chart_type: ChartType,
    question_type: QuestionType,
    difficulty: Difficulty,
    hard_mode: bool = False,
    anti_leak_v2: bool = False,
) -> ChartSpec:
    """Build a complete, deterministic ChartSpec satisfying all constraints."""
    rng = random.Random(seed)
    theme = THEMES[rng.randrange(len(THEMES))]
    n_challenges = max(3, challenge_count_for_difficulty(question_type, difficulty)) if hard_mode else challenge_count_for_difficulty(question_type, difficulty)
    challenges = select_challenges(rng, chart_type, n_challenges)

    if hard_mode:
        if ChallengeType.NO_DATA_LABELS not in challenges:
            challenges.insert(0, ChallengeType.NO_DATA_LABELS)
        if ChallengeType.MISLEADING_TITLE not in challenges and rng.random() < 0.45:
            challenges.append(ChallengeType.MISLEADING_TITLE)

    # Ensure challenges match question constraints cleanly
    if (
        question_type == QuestionType.COUNT_ABOVE_THRESHOLD
        and ChallengeType.REFERENCE_LINE_THRESHOLD not in challenges
        and ChallengeType.DUAL_AXIS not in challenges
        and chart_type != ChartType.PIE_DONUT
    ):
        challenges.append(ChallengeType.REFERENCE_LINE_THRESHOLD)

    palette = get_palette(challenges)
    use_time = (
        chart_type == ChartType.LINE
        or question_type in (QuestionType.TREND_DIRECTION, QuestionType.LARGEST_CHANGE_BETWEEN_PERIODS)
    )

    if ChallengeType.DENSE_CATEGORIES in challenges or (
        hard_mode and chart_type in (ChartType.BAR, ChartType.LINE)
    ):
        pool = theme.time_categories if use_time else theme.categories
        n_cats = min(len(pool), rng.randint(10, 13))
        categories = list(pool[:n_cats])
    elif chart_type == ChartType.PIE_DONUT:
        n_cats = 6 if hard_mode else rng.randint(4, 6)
        categories = list(theme.categories[:n_cats])
    elif chart_type in (ChartType.GROUPED_BAR, ChartType.STACKED_BAR):
        n_cats = rng.randint(5, 8) if hard_mode else rng.randint(4, 6)
        categories = list((theme.time_categories if use_time else theme.categories)[:n_cats])
    elif chart_type == ChartType.SCATTER:
        categories = []
    else:
        n_cats = rng.randint(5, 8)
        categories = list((theme.time_categories if use_time else theme.categories)[:n_cats])

    secondary_y_label: str | None = None
    sec_min: float | None = None
    sec_max: float | None = None
    sec_step: float | None = None

    if chart_type == ChartType.SCATTER:
        n_scatter_series = rng.choice([3, 4]) if hard_mode else 2
        series_list, y_min, y_max, y_minor, y_major = _build_scatter_series(
            rng, theme, challenges, question_type, palette, n_series=n_scatter_series, anti_leak_v2=anti_leak_v2
        )
        units = theme.units
        x_label = theme.scatter_x_label
        y_label = theme.y_label
    elif chart_type == ChartType.PIE_DONUT:
        shares = _generate_pie_shares(rng, len(categories))
        series_list = [SeriesData(name="Share (%)", values=shares, color=palette[0])]
        y_min, y_max, y_minor, y_major = 0.0, 100.0, 5.0, 20.0
        units = "%"
        x_label = theme.x_label
        y_label = "Share (%)"
    elif chart_type == ChartType.STACKED_BAR:
        n_series = rng.choice([3, 4]) if hard_mode else 3
        n_cats = len(categories)
        seg_max = theme.value_min + (theme.value_max - theme.value_min) * 0.42
        seg_step = theme.step
        series_vals: list[list[float]] = []
        for _s_idx in range(n_series):
            vals = _generate_distinct_values(
                rng, n_cats, seg_step * 2, seg_max, seg_step, min_gap=seg_step
            )
            series_vals.append(vals)
        # Ensure stacked bar totals have no ties and >= 4% span gap
        totals = [sum(series_vals[s][c] for s in range(n_series)) for c in range(n_cats)]
        max_tot = max(totals) if totals else 100.0
        for i in range(n_cats):
            for j in range(i + 1, n_cats):
                if abs(totals[i] - totals[j]) < max(seg_step, max_tot * 0.045):
                    series_vals[0][i] = round(series_vals[0][i] + seg_step * 2, 4)
                    totals[i] = sum(series_vals[s][i] for s in range(n_series))
        series_list = [
            SeriesData(name=theme.series_names[s_idx], values=series_vals[s_idx], color=palette[s_idx])
            for s_idx in range(n_series)
        ]
        all_vals = [v for ser in series_list for v in ser.values]
        y_min, y_max, y_minor, y_major = _compute_clean_axis_bounds(
            all_vals, theme, challenges, is_stacked=True, stacked_totals=totals
        )
        units = theme.units
        x_label = theme.x_label
        y_label = theme.y_label
    else:
        # BAR, GROUPED_BAR, LINE
        if chart_type == ChartType.BAR:
            n_series = 1
        elif ChallengeType.DUAL_AXIS in challenges:
            n_series = 2
        elif hard_mode:
            n_series = rng.choice([3, 4, 5]) if chart_type == ChartType.LINE else rng.choice([3, 4])
        else:
            n_series = rng.choice([2, 3])
        n_cats = len(categories)
        series_list = []

        if ChallengeType.LOG_SCALE in challenges:
            log_ticks = [15.0, 25.0, 45.0, 80.0, 140.0, 240.0, 420.0, 750.0, 30.0, 60.0, 110.0, 200.0, 350.0, 620.0]
            for s_idx in range(n_series):
                pool = list(log_ticks)
                rng.shuffle(pool)
                vals = pool[:n_cats]
                series_list.append(SeriesData(name=theme.series_names[s_idx], values=vals, color=palette[s_idx]))
            y_min, y_max, y_minor, y_major = 10.0, 1000.0, 10.0, 100.0
        else:
            span = theme.value_max - theme.value_min
            min_gap = max(theme.step, span * (0.04 if hard_mode else 0.045))
            for s_idx in range(n_series):
                is_sec = s_idx == 1 and ChallengeType.DUAL_AXIS in challenges
                if is_sec:
                    sec_span = theme.secondary_max - theme.secondary_min
                    vals = _generate_distinct_values(
                        rng, n_cats, theme.secondary_min + theme.secondary_step, theme.secondary_max - theme.secondary_step,
                        theme.secondary_step, max(theme.secondary_step, sec_span * 0.05)
                    )
                    series_list.append(
                        SeriesData(name=theme.secondary_y_label, values=vals, color=palette[s_idx], secondary_axis=True)
                    )
                    secondary_y_label = theme.secondary_y_label
                    sec_min = float(theme.secondary_min)
                    sec_max = float(theme.secondary_max)
                    sec_step = float(theme.secondary_step)
                elif question_type == QuestionType.TREND_DIRECTION and (s_idx == 0 or anti_leak_v2):
                    kinds = ["increasing", "decreasing", "peak_mid", "fluctuating"] if anti_leak_v2 else ["increasing", "decreasing", "fluctuating"]
                    kind = rng.choice(kinds)
                    vals = _generate_trend_values(rng, n_cats, theme.value_min, theme.value_max, theme.step, kind)
                    series_list.append(SeriesData(name=theme.series_names[s_idx], values=vals, color=palette[s_idx]))
                elif ChallengeType.OVERLAPPING_SERIES in challenges and s_idx > 0:
                    base = series_list[0].values
                    vals = [
                        round(max(theme.value_min, min(theme.value_max, b + rng.choice([-2, -1, 1, 2]) * theme.step)), 4)
                        for b in base
                    ]
                    # Keep distinct within series
                    for i in range(len(vals)):
                        while vals.count(vals[i]) > 1:
                            vals[i] = round(vals[i] + theme.step, 4)
                    series_list.append(SeriesData(name=theme.series_names[s_idx], values=vals, color=palette[s_idx]))
                else:
                    vals = _generate_distinct_values(
                        rng, n_cats, theme.value_min + theme.step, theme.value_max - theme.step, theme.step, min_gap
                    )
                    series_list.append(SeriesData(name=theme.series_names[s_idx], values=vals, color=palette[s_idx]))

            primary_vals = [v for ser in series_list if not ser.secondary_axis for v in ser.values]
            y_min, y_max, y_minor, y_major = _compute_clean_axis_bounds(primary_vals, theme, challenges)

        units = theme.units
        x_label = "Period" if use_time else theme.x_label
        y_label = theme.y_label

    title = f"Share of {theme.title}" if chart_type == ChartType.PIE_DONUT else theme.title
    display_title = title
    misleading_callout: str | None = None
    if ChallengeType.MISLEADING_TITLE in challenges:
        misleading_callout = rng.choice(theme.misleading_claims)

    ref_threshold: float | None = None
    ref_label: str | None = None
    if ChallengeType.REFERENCE_LINE_THRESHOLD in challenges and chart_type != ChartType.PIE_DONUT:
        prim_vals = [v for ser in series_list if not ser.secondary_axis for v in ser.values]
        if chart_type == ChartType.STACKED_BAR:
            prim_vals = [sum(ser.values[i] for ser in series_list) for i in range(len(categories))]
        ref_threshold = _pick_safe_threshold(prim_vals, y_min, y_max, y_minor)
        t_disp = int(ref_threshold) if abs(ref_threshold - round(ref_threshold)) < 1e-6 else round(ref_threshold, 1)
        ref_label = f"Target: {t_disp} {units}"

    base_opts = RenderOptions(
        show_data_labels=True,
        y_min=y_min,
        y_max=y_max,
        y_minor_step=y_minor,
        y_major_step=y_major,
        secondary_y_min=sec_min,
        secondary_y_max=sec_max,
        secondary_y_minor_step=sec_step,
        is_donut=(chart_type == ChartType.PIE_DONUT and rng.random() < 0.5),
        reference_threshold=ref_threshold,
        reference_label=ref_label,
        misleading_callout=misleading_callout,
    )
    render_opts = apply_challenge_render_options(base_opts, challenges)

    spec = ChartSpec(
        seed=seed,
        chart_type=chart_type,
        theme_id=theme.theme_id,
        domain=theme.domain,
        title=title,
        display_title=display_title,
        x_label=x_label,
        y_label=y_label,
        secondary_y_label=secondary_y_label,
        units=units,
        categories=categories,
        series=series_list,
        active_challenges=challenges,
        render_options=render_opts,
        anti_leak_v2=anti_leak_v2,
    )
    # Also ensure threshold clearance if question is COUNT_ABOVE_THRESHOLD without reference_line_threshold
    if question_type == QuestionType.COUNT_ABOVE_THRESHOLD and render_opts.reference_threshold is None:
        plan = derive_query_plan(spec, question_type)
        # Re-snap threshold cleanly away from data values
        s_vals = (
            [sum(ser.values[i] for ser in spec.series) for i in range(len(categories))]
            if chart_type == ChartType.STACKED_BAR
            else spec.series[plan.series_idx].values
        )
        safe_t = _pick_safe_threshold(s_vals, y_min, y_max, y_minor)
        spec.render_options.reference_threshold = safe_t
        t_disp = int(safe_t) if abs(safe_t - round(safe_t)) < 1e-6 else round(safe_t, 1)
        spec.render_options.reference_label = f"Threshold: {t_disp} {units}"

    spec.spec_hash = compute_spec_hash(spec)
    return spec
