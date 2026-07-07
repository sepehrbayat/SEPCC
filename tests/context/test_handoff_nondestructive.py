"""``core.context.handoff.regenerate_handoff`` must never scrape the transcript
over hand-authored FCC context.

The session wrapper (`cli/entrypoints.py`) calls ``regenerate_handoff`` for every
tracked terminal session's project root. The original implementation rebuilt
``handoff.md`` by summarizing the turn transcript into ``## Current State`` and
regex-appended matching lines to ``decisions.md``. Run against a project whose
handoff/decisions are hand-authored and committed, that destroyed real content
(observed clobbering a downstream repo's handoff with scraped chat fragments,
including a factually wrong value). Handoff/decisions are human-owned: preserve
an existing handoff exactly, never touch decisions, only seed when absent.
"""

from __future__ import annotations

import json
from pathlib import Path

from core.context.handoff import regenerate_handoff

_HANDOFF = "\n".join(
    [
        "# FCC Handoff",
        "",
        "## Must Not Forget",
        "- Canonical fact that must survive.",
        "",
        "## Current State",
        "- Hand-authored current state that must survive.",
        "",
        "## Decisions",
        "- A real, deliberately recorded decision.",
        "",
        "## Next Steps",
        "- Do the next thing.",
        "",
    ]
)


def _make_transcript(tmp_path: Path) -> Path:
    path = tmp_path / "transcript.jsonl"
    path.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "role": "assistant",
                        "content": "We never do X; the chosen approach is Y.",
                    }
                ),
                json.dumps({"role": "user", "content": "Please continue."}),
            ]
        ),
        encoding="utf-8",
    )
    return path


def _context_dir(tmp_path: Path) -> Path:
    ctx = tmp_path / ".fcc" / "context"
    ctx.mkdir(parents=True)
    (ctx / "facts.md").write_text(
        "# Project Facts\n- A durable fact.\n", encoding="utf-8"
    )
    return ctx


def test_regenerate_preserves_hand_authored_handoff(tmp_path: Path) -> None:
    ctx = _context_dir(tmp_path)
    (ctx / "handoff.md").write_text(_HANDOFF, encoding="utf-8")
    transcript = _make_transcript(tmp_path)

    regenerate_handoff(tmp_path, transcript)

    after = (ctx / "handoff.md").read_text(encoding="utf-8")
    assert after == _HANDOFF  # byte-identical: never scraped over
    assert "chosen approach is Y" not in after


def test_regenerate_never_scrapes_decisions(tmp_path: Path) -> None:
    ctx = _context_dir(tmp_path)
    (ctx / "handoff.md").write_text(_HANDOFF, encoding="utf-8")
    decisions = ctx / "decisions.md"
    original = "# Decisions\n\n- An existing, deliberate decision.\n"
    decisions.write_text(original, encoding="utf-8")
    transcript = _make_transcript(tmp_path)

    regenerate_handoff(tmp_path, transcript)

    assert decisions.read_text(encoding="utf-8") == original


def test_regenerate_seeds_when_handoff_absent(tmp_path: Path) -> None:
    ctx = _context_dir(tmp_path)

    regenerate_handoff(tmp_path, None)

    seeded = (ctx / "handoff.md").read_text(encoding="utf-8")
    assert "# FCC Handoff" in seeded
    assert "## Current State" in seeded
