"""Template structure_json: presets, validation, and writer-friendly text."""

from __future__ import annotations

import json
from typing import Any, Optional, Tuple

# Optional fields on each outline item (visual builder + writer prompt).
OUTLINE_OPTIONAL_KEYS: tuple[str, ...] = (
    "intent",
    "keywords",
    "cta",
    "target_words",
    "reader_question",
    "content_slant",
    "must_include",
)


# Presets: rich outlines the UI can apply without hand-writing JSON.
TEMPLATE_PRESETS: list[dict[str, Any]] = [
    {
        "id": "pillar_guide",
        "name": "Pillar / ultimate guide",
        "description": "Broad authority piece: hook, education, proof, FAQs, CTA.",
        "structure": {
            "outline": [
                {"level": "h2", "title": "Introduction — problem & promise"},
                {"level": "h2", "title": "What readers need to know first"},
                {"level": "h2", "title": "Deep dive — steps, frameworks, or examples"},
                {"level": "h2", "title": "Proof — data, cases, or social proof"},
                {"level": "h2", "title": "Objections & edge cases"},
                {"level": "h2", "title": "FAQ"},
                {"level": "h2", "title": "Conclusion & clear CTA"},
            ]
        },
    },
    {
        "id": "listicle",
        "name": "Listicle / ranked picks",
        "description": "Numbered or bulleted list with criteria and takeaways.",
        "structure": {
            "outline": [
                {"level": "h2", "title": "Hook — why this list matters now"},
                {"level": "h2", "title": "How we evaluated options"},
                {"level": "h2", "title": "Top picks (expand each as H3 items)"},
                {"level": "h2", "title": "Honorable mentions"},
                {"level": "h2", "title": "What to choose (decision guide)"},
                {"level": "h2", "title": "FAQ"},
                {"level": "h2", "title": "Next steps"},
            ]
        },
    },
    {
        "id": "local_service",
        "name": "Local service landing",
        "description": "Geo + trust + offer; tuned for local SEO.",
        "structure": {
            "outline": [
                {"level": "h2", "title": "Local hook — neighborhood intent"},
                {"level": "h2", "title": "Services you offer (scannable)"},
                {"level": "h2", "title": "Why choose you (credentials, guarantees)"},
                {"level": "h2", "title": "Areas served & response times"},
                {"level": "h2", "title": "Process — what happens when they book"},
                {"level": "h2", "title": "FAQ (local questions)"},
                {"level": "h2", "title": "Strong CTA — call / WhatsApp / form"},
            ]
        },
    },
    {
        "id": "comparison",
        "name": "Comparison / vs",
        "description": "Side-by-side decision content.",
        "structure": {
            "outline": [
                {"level": "h2", "title": "Who this comparison is for"},
                {"level": "h2", "title": "Quick verdict (no fluff)"},
                {"level": "h2", "title": "Criteria matrix"},
                {"level": "h2", "title": "Option A — pros & cons"},
                {"level": "h2", "title": "Option B — pros & cons"},
                {"level": "h2", "title": "When to pick which"},
                {"level": "h2", "title": "FAQ"},
            ]
        },
    },
    {
        "id": "how_to",
        "name": "How-to tutorial",
        "description": "Sequential steps with checkpoints.",
        "structure": {
            "outline": [
                {"level": "h2", "title": "Outcome — what they will achieve"},
                {"level": "h2", "title": "Prerequisites & tools"},
                {"level": "h2", "title": "Step-by-step (use H3 per step)"},
                {"level": "h2", "title": "Troubleshooting"},
                {"level": "h2", "title": "FAQ"},
                {"level": "h2", "title": "Wrap-up"},
            ]
        },
    },
    {
        "id": "thought_leadership",
        "name": "Thought leadership / POV",
        "description": "Opinion + trend + recommendation.",
        "structure": {
            "outline": [
                {"level": "h2", "title": "Bold thesis"},
                {"level": "h2", "title": "Context — what changed in the market"},
                {"level": "h2", "title": "Argument — evidence & examples"},
                {"level": "h2", "title": "Counterpoints you respect"},
                {"level": "h2", "title": "What leaders should do next"},
                {"level": "h2", "title": "FAQ"},
            ]
        },
    },
    {
        "id": "case_study",
        "name": "Case study",
        "description": "Challenge → approach → results.",
        "structure": {
            "outline": [
                {"level": "h2", "title": "Client context (anonymized if needed)"},
                {"level": "h2", "title": "Challenge & constraints"},
                {"level": "h2", "title": "Approach & implementation"},
                {"level": "h2", "title": "Results & metrics"},
                {"level": "h2", "title": "Lessons learned"},
                {"level": "h2", "title": "FAQ"},
                {"level": "h2", "title": "CTA — replicate this outcome"},
            ]
        },
    },
]


def get_preset_by_id(preset_id: str) -> Optional[dict[str, Any]]:
    for p in TEMPLATE_PRESETS:
        if p.get("id") == preset_id:
            return p
    return None


def validate_structure_json(raw: Optional[str]) -> Tuple[bool, Any, Optional[str]]:
    """
    Returns (ok, parsed_or_None, error_message).
    Empty / whitespace-only is valid (no custom structure).
    """
    if raw is None:
        return True, None, None
    s = str(raw).strip()
    if not s:
        return True, None, None
    try:
        parsed = json.loads(s)
    except json.JSONDecodeError as e:
        return False, None, str(e)
    if isinstance(parsed, (str, int, float, bool)):
        return False, None, "Structure must be a JSON object or array, not a primitive"
    dumped = json.dumps(parsed)
    if len(dumped) > 48000:
        return False, None, "Structure JSON is too large (max ~48KB)"
    return True, parsed, None


def _outline_item_writer_detail(item: dict[str, Any]) -> list[str]:
    """Extra bullet lines for one outline dict (metadata for the writer)."""
    detail: list[str] = []
    intent = str(item.get("intent") or "").strip()
    if intent:
        detail.append(f"     • Intent: {intent}")
    rq = str(item.get("reader_question") or "").strip()
    if rq:
        detail.append(f"     • Answer this reader question: {rq}")
    kw = str(item.get("keywords") or "").strip()
    if kw:
        detail.append(f"     • Weave in keywords/phrases: {kw}")
    slant = str(item.get("content_slant") or "").strip()
    if slant:
        detail.append(f"     • Content slant: {slant}")
    must = str(item.get("must_include") or "").strip()
    if must:
        detail.append(f"     • Must include: {must}")
    tw = item.get("target_words")
    if tw is not None and str(tw).strip():
        detail.append(f"     • Rough target length for this section: ~{tw} words")
    cta = str(item.get("cta") or "").strip()
    if cta:
        detail.append(f"     • Section CTA / close: {cta}")
    return detail


def _format_outline_block_item(index: int, item: dict[str, Any]) -> str:
    typ = str(item.get("type") or item.get("kind") or item.get("level") or "section").strip()
    title = str(
        item.get("text")
        or item.get("title")
        or item.get("heading")
        or item.get("heading_hint")
        or item.get("hint")
        or ""
    ).strip()
    note = str(item.get("note") or item.get("description") or "").strip()
    head = f"{index}. [{str(typ).upper()}] {title}".strip()
    if note:
        head += f" — {note}"
    extras = _outline_item_writer_detail(item)
    if extras:
        return head + "\n" + "\n".join(extras)
    return head


def structure_to_writer_instruction(parsed: Any) -> str:
    """Human-readable block for BlogWriterAgent (plain text, not Python repr)."""
    if parsed is None:
        return ""

    if isinstance(parsed, list):
        lines = []
        for i, item in enumerate(parsed, start=1):
            if isinstance(item, dict):
                lines.append(_format_outline_block_item(i, item))
            else:
                lines.append(f"{i}. {item}")
        return "\n".join(lines)

    if isinstance(parsed, dict):
        if "outline" in parsed and isinstance(parsed["outline"], list):
            return structure_to_writer_instruction(parsed["outline"])
        if "blocks" in parsed and isinstance(parsed["blocks"], list):
            return structure_to_writer_instruction(parsed["blocks"])
        if "sections" in parsed and isinstance(parsed["sections"], list):
            return "Section themes (in order):\n" + "\n".join(
                f"  • {s}" for s in parsed["sections"] if isinstance(s, str)
            )
        # Generic object: compact JSON for the model
        try:
            return json.dumps(parsed, indent=2)[:12000]
        except TypeError:
            return str(parsed)[:12000]

    return str(parsed)[:8000]


def template_structure_instruction(structure_json_field: Optional[str]) -> Optional[str]:
    """Parse CSV field and return writer instruction string, or None."""
    if not structure_json_field:
        return None
    ok, parsed, err = validate_structure_json(structure_json_field)
    if not ok or parsed is None:
        return None
    text = structure_to_writer_instruction(parsed)
    return text.strip() or None


def _coerce_target_words(raw: Any) -> Optional[int]:
    if raw is None:
        return None
    s = str(raw).strip()
    if not s:
        return None
    try:
        n = int(s)
    except (TypeError, ValueError):
        return None
    if n < 0 or n > 5000:
        return None
    return n


def outline_entry_from_row(r: dict[str, Any]) -> Optional[dict[str, Any]]:
    """Single outline object from a UI/API row dict; None if no title."""
    title = (r.get("title") or "").strip()
    if not title:
        return None
    level = (r.get("level") or "h2").strip().lower()
    if level not in ("h2", "h3", "h4"):
        level = "h2"
    entry: dict[str, Any] = {"level": level, "title": title}
    for key in OUTLINE_OPTIONAL_KEYS:
        if key == "target_words":
            tw = _coerce_target_words(r.get("target_words"))
            if tw is not None:
                entry["target_words"] = tw
            continue
        val = str(r.get(key) or "").strip()
        if val:
            entry[key] = val
    return entry


def rows_to_structure_json(rows: list[dict[str, Any]]) -> str:
    """Build canonical JSON from UI rows (level, title, optional metadata)."""
    outline = []
    for r in rows:
        ent = outline_entry_from_row(r)
        if ent:
            outline.append(ent)
    if not outline:
        return ""
    return json.dumps({"outline": outline}, ensure_ascii=False)


def _normalize_heading_level(raw: Any) -> str:
    s = str(raw or "h2").strip().lower()
    if s in ("h2", "h3", "h4"):
        return s
    if s in ("2", "3", "4"):
        return f"h{s}"
    return "h2"


def _outline_dict_to_ui_row(item: dict[str, Any], *, legacy_keys: bool) -> dict[str, str]:
    """Map stored outline object to flat string dict for the visual builder."""
    if legacy_keys:
        row: dict[str, str] = {
            "level": _normalize_heading_level(item.get("type") or item.get("level")),
            "title": item.get("text") or item.get("title") or item.get("heading_hint") or "",
        }
    else:
        row = {
            "level": _normalize_heading_level(item.get("level") or item.get("type")),
            "title": item.get("title") or item.get("text") or item.get("heading_hint") or "",
        }
    tw = item.get("target_words")
    if tw is not None and str(tw).strip():
        try:
            row["target_words"] = str(int(float(tw)))
        except (TypeError, ValueError):
            row["target_words"] = str(tw).strip()
    for key in OUTLINE_OPTIONAL_KEYS:
        if key == "target_words":
            continue
        v = item.get(key)
        if v is not None and str(v).strip():
            row[key] = str(v).strip()
    return row


def try_parse_outline_rows(structure_json_field: Optional[str]) -> Tuple[Optional[list[dict[str, str]]], Optional[str]]:
    """
    If JSON matches visual builder shape, return rows for the UI.
    Otherwise return (None, raw_json_string_for_advanced).
    """
    if not structure_json_field or not str(structure_json_field).strip():
        return [], None
    ok, parsed, _ = validate_structure_json(structure_json_field)
    if not ok:
        return None, structure_json_field
    raw_fallback = str(structure_json_field).strip()

    if isinstance(parsed, dict) and "outline" in parsed and isinstance(parsed["outline"], list):
        rows = []
        for item in parsed["outline"]:
            if isinstance(item, dict):
                rows.append(_outline_dict_to_ui_row(item, legacy_keys=False))
        return rows, None

    if isinstance(parsed, list) and parsed:
        rows = []
        for item in parsed:
            if isinstance(item, dict):
                rows.append(_outline_dict_to_ui_row(item, legacy_keys=True))
            else:
                rows.append({"level": "h2", "title": str(item)})
        return rows, None

    return None, raw_fallback
