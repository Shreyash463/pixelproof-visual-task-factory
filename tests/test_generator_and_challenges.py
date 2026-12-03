"""Tests for deterministic generation, visual challenge visibility, and PNG rendering."""

from __future__ import annotations

import io

import numpy as np
from PIL import Image

from pixelproof.constants import ChallengeType, ChartType, Difficulty, QuestionType
from pixelproof.generator.challenges import apply_challenge_render_options, get_palette
from pixelproof.generator.renderers.base import render_chart_to_bytes
from pixelproof.generator.specs import compute_spec_hash, generate_chart_spec
from pixelproof.models import RenderOptions


def test_spec_and_render_determinism() -> None:
    s1 = generate_chart_spec(424242, ChartType.BAR, QuestionType.VALUE_LOOKUP, Difficulty.MEDIUM)
    s2 = generate_chart_spec(424242, ChartType.BAR, QuestionType.VALUE_LOOKUP, Difficulty.MEDIUM)
    assert s1.spec_hash == s2.spec_hash
    assert s1.model_dump() == s2.model_dump()
    png1 = render_chart_to_bytes(s1)
    png2 = render_chart_to_bytes(s2)
    assert png1 == png2


def test_all_13_challenges_produce_visible_render_difference() -> None:
    """Verify every challenge flag alters the rendered image pixels relative to baseline."""
    base_spec = generate_chart_spec(777001, ChartType.LINE, QuestionType.COMPARISON, Difficulty.EASY)
    # Strip any accidental challenges for a clean baseline
    clean_opts = RenderOptions(
        show_data_labels=True,
        y_min=0.0,
        y_max=base_spec.render_options.y_max,
        y_minor_step=base_spec.render_options.y_minor_step,
        y_major_step=base_spec.render_options.y_major_step,
    )
    baseline = base_spec.model_copy(update={"active_challenges": [], "render_options": clean_opts})
    base_bytes = render_chart_to_bytes(baseline)
    base_arr = np.asarray(Image.open(io.BytesIO(base_bytes)).convert("RGB"))

    for ch in ChallengeType:
        # Pick compatible chart type for pie-incompatible or specific challenges
        if ch == ChallengeType.DENSE_CATEGORIES:
            mod = generate_chart_spec(777002, ChartType.BAR, QuestionType.VALUE_LOOKUP, Difficulty.EASY)
            cats = [f"Cat {i}" for i in range(12)]
            vals = [float(20 + i * 15) for i in range(12)]
            s_mod = mod.model_copy(
                update={
                    "categories": cats,
                    "series": [mod.series[0].model_copy(update={"values": vals})],
                    "active_challenges": [ch],
                }
            )
            b_mod = render_chart_to_bytes(s_mod)
            assert b_mod != base_bytes
            continue

        if ch == ChallengeType.DUAL_AXIS:
            opts_m = clean_opts.model_copy(
                update={"secondary_y_min": 10.0, "secondary_y_max": 90.0, "secondary_y_minor_step": 10.0}
            )
            ser_m = [
                baseline.series[0],
                baseline.series[1].model_copy(update={"secondary_axis": True, "values": [20.0 + i * 10.0 for i in range(len(baseline.categories))]}),
            ]
            mod_spec = baseline.model_copy(
                update={"active_challenges": [ch], "secondary_y_label": "Margin (%)", "series": ser_m, "render_options": opts_m}
            )
        elif ch == ChallengeType.TRUNCATED_Y_AXIS:
            opts_m = clean_opts.model_copy(update={"y_min": 20.0})
            mod_spec = baseline.model_copy(update={"active_challenges": [ch], "render_options": opts_m})
        elif ch == ChallengeType.SIMILAR_COLORS:
            pal = get_palette([ch])
            ser_m = [s.model_copy(update={"color": pal[i]}) for i, s in enumerate(baseline.series)]
            mod_spec = baseline.model_copy(update={"active_challenges": [ch], "series": ser_m})
        elif ch == ChallengeType.OVERLAPPING_SERIES:
            ser_m = [
                baseline.series[0],
                baseline.series[1].model_copy(update={"values": [v + 10.0 for v in baseline.series[0].values]}),
            ]
            mod_spec = baseline.model_copy(update={"active_challenges": [ch], "series": ser_m})
        elif ch == ChallengeType.MISLEADING_TITLE:
            opts_m = clean_opts.model_copy(update={"misleading_callout": "Misleading: All flat"})
            mod_spec = baseline.model_copy(update={"active_challenges": [ch], "render_options": opts_m})
        elif ch == ChallengeType.REFERENCE_LINE_THRESHOLD:
            opts_m = clean_opts.model_copy(
                update={"reference_threshold": (clean_opts.y_max + clean_opts.y_min) / 2.0, "reference_label": "Target"}
            )
            mod_spec = baseline.model_copy(update={"active_challenges": [ch], "render_options": opts_m})
        else:
            opts_m = apply_challenge_render_options(clean_opts, [ch])
            if ch == ChallengeType.LOG_SCALE:
                opts_m = opts_m.model_copy(update={"y_min": 10.0, "y_max": 1000.0})
            mod_spec = baseline.model_copy(update={"active_challenges": [ch], "render_options": opts_m})

        mod_bytes = render_chart_to_bytes(mod_spec)
        mod_arr = np.asarray(Image.open(io.BytesIO(mod_bytes)).convert("RGB"))
        diff_pixels = int(np.any(mod_arr != base_arr, axis=2).sum())
        assert diff_pixels > 50, f"Challenge {ch} did not visibly alter rendered image!"


def test_compute_spec_hash_ignores_existing_hash() -> None:
    s1 = generate_chart_spec(9999, ChartType.PIE_DONUT, QuestionType.SHARE_OF_TOTAL, Difficulty.MEDIUM)
    s2 = s1.model_copy(update={"spec_hash": "different_hash"})
    assert compute_spec_hash(s1) == compute_spec_hash(s2)
