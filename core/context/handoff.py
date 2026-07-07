"""Read and write deterministic FCC handoff files."""

from __future__ import annotations

from pathlib import Path

from core.context.summarizer import (
    compact_lines,
    extract_decisions,
    extract_section,
    summarize_transcript,
)

CONTEXT_DIR = Path(".fcc") / "context"
FACTS_FILE = CONTEXT_DIR / "facts.md"
DECISIONS_FILE = CONTEXT_DIR / "decisions.md"
HANDOFF_FILE = CONTEXT_DIR / "handoff.md"


def build_handoff(
    *,
    transcript_text: str,
    existing_handoff: str = "",
    facts_text: str = "",
    decisions_text: str = "",
    structural_context: str = "",
) -> str:
    """Build the compact current-state handoff from durable inputs."""
    must_section = extract_section(existing_handoff, "Must Not Forget")
    must_lines = compact_lines(
        "\n".join(part for part in (must_section, facts_text) if part.strip()),
        max_lines=8,
        max_chars=1200,
    )
    if not must_lines:
        must_lines = "- Add project-critical facts to CLAUDE.local.md."

    current_state = "\n".join(summarize_transcript(transcript_text, max_items=5))
    decision_lines = extract_decisions(
        "\n".join(part for part in (transcript_text, decisions_text) if part.strip()),
        max_items=5,
    )
    decisions = "\n".join(decision_lines) or "- No new decisions detected."

    sections = [
        "# FCC Handoff",
        "",
        "## Must Not Forget",
        must_lines,
        "",
        "## Current State",
        current_state,
        "",
    ]

    if structural_context:
        sections.extend([structural_context, "", ""])

    sections.extend(
        [
            "## Decisions",
            decisions,
            "",
            "## Next Steps",
            "- Run /verify-context before major edits.",
            "- Store raw logs in the SQLite sidecar; do not replay them into chat.",
            "",
        ]
    )

    return "\n".join(sections)


def regenerate_handoff(project_root: Path, transcript_path: Path | str | None) -> str:
    """Seed a starter handoff only when absent; never scrape over authored context.

    This runs for every tracked terminal session's project root (see
    ``cli/entrypoints.py``). It used to rewrite ``handoff.md`` from the turn
    transcript (``## Current State`` became a transcript summary, ``facts.md`` was
    folded into Must Not Forget) and regex-append ``decisions.md``. Run against a
    project whose FCC context is hand-authored and committed, that destroyed real
    content (observed clobbering a downstream repo's handoff/decisions with scraped
    chat fragments, including a factually wrong value). Handoff and decisions are
    human-owned: an existing handoff is returned unchanged, ``decisions.md`` is
    never written, and only a MISSING/empty handoff is seeded from durable facts.
    ``transcript_path`` is retained for call-site compatibility and unused.
    """
    context_dir = project_root / CONTEXT_DIR
    context_dir.mkdir(parents=True, exist_ok=True)

    handoff_path = project_root / HANDOFF_FILE
    existing_handoff = _read_text(handoff_path)
    if existing_handoff.strip():
        # Hand-authored handoff exists — never scrape over it.
        return existing_handoff

    facts_text = _read_text(project_root / FACTS_FILE)
    seeded = build_handoff(transcript_text="", facts_text=facts_text)
    tmp_path = handoff_path.with_suffix(".tmp")
    tmp_path.write_text(seeded, encoding="utf-8")
    tmp_path.replace(handoff_path)
    return seeded


def must_not_forget(project_root: Path, *, max_chars: int = 1200) -> str:
    """Return only the handoff's must-not-forget section."""
    handoff = _read_text(project_root / HANDOFF_FILE)
    return compact_lines(
        extract_section(handoff, "Must Not Forget"),
        max_lines=8,
        max_chars=max_chars,
    )


def _read_text(path: Path) -> str:
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")
