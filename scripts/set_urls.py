"""Replace live URL and demo video placeholders across PixelProof submission and report docs."""

from __future__ import annotations

import argparse
from pathlib import Path

LIVE_PLACEHOLDER = "PASTE_LIVE_URL_HERE"
VIDEO_PLACEHOLDER = "PASTE_VIDEO_URL_HERE"

TARGET_DOC_PATHS: tuple[str, ...] = (
    "README.md",
    "SUBMISSION.md",
    "docs/DEMO_SCRIPT.md",
    "docs/REPORT.md",
)


def patch_urls(
    live_url: str,
    video_url: str,
    root: Path | None = None,
) -> dict[str, dict[str, int]]:
    """Replace PASTE_LIVE_URL_HERE and PASTE_VIDEO_URL_HERE across documentation files."""
    base = (root or Path(__file__).resolve().parent.parent).resolve()
    summary: dict[str, dict[str, int]] = {}
    for rel in TARGET_DOC_PATHS:
        path = base / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        live_count = text.count(LIVE_PLACEHOLDER) if live_url != LIVE_PLACEHOLDER else 0
        video_count = text.count(VIDEO_PLACEHOLDER) if video_url != VIDEO_PLACEHOLDER else 0
        updated = text
        if live_count:
            updated = updated.replace(LIVE_PLACEHOLDER, live_url)
        if video_count:
            updated = updated.replace(VIDEO_PLACEHOLDER, video_url)
        if updated != text:
            path.write_text(updated, encoding="utf-8")
        summary[rel] = {"live_replaced": live_count, "video_replaced": video_count}
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Patch PASTE_LIVE_URL_HERE and PASTE_VIDEO_URL_HERE in PixelProof docs."
    )
    parser.add_argument("live_url", help="Deployed live application URL")
    parser.add_argument("video_url", help="Demo video URL (or PASTE_VIDEO_URL_HERE to keep placeholder)")
    args = parser.parse_args()

    res = patch_urls(args.live_url.strip(), args.video_url.strip())
    for rel, counts in res.items():
        print(f"{rel}: live_replaced={counts['live_replaced']}, video_replaced={counts['video_replaced']}")


if __name__ == "__main__":
    main()
