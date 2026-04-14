"""Tests for template structure validation and writer instructions."""

import json

from utils.template_structure import (
    TEMPLATE_PRESETS,
    get_preset_by_id,
    outline_entry_from_row,
    rows_to_structure_json,
    structure_to_writer_instruction,
    template_structure_instruction,
    try_parse_outline_rows,
    validate_structure_json,
)


def test_validate_empty_ok():
    ok, parsed, err = validate_structure_json("")
    assert ok and parsed is None and err is None


def test_validate_invalid_json():
    ok, _, err = validate_structure_json("{bad")
    assert not ok and err


def test_validate_primitive_rejected():
    ok, _, _ = validate_structure_json('"just a string"')
    assert not ok


def test_writer_instruction_from_outline():
    raw = json.dumps({"outline": [{"level": "h2", "title": "Intro"}, {"level": "h3", "title": "Details"}]})
    instr = template_structure_instruction(raw)
    assert instr
    assert "INTRO" in instr.upper() or "Intro" in instr


def test_try_parse_outline_rows():
    raw = json.dumps({"outline": [{"level": "h2", "title": "A"}]})
    rows, adv = try_parse_outline_rows(raw)
    assert adv is None
    assert rows and rows[0]["title"] == "A"


def test_presets_exist():
    assert len(TEMPLATE_PRESETS) >= 5
    assert get_preset_by_id("pillar_guide") is not None


def test_sections_dict_format():
    raw = json.dumps({"sections": ["a", "b", "c"]})
    text = structure_to_writer_instruction(json.loads(raw))
    assert "a" in text and "b" in text


def test_writer_instruction_includes_section_metadata():
    raw = json.dumps({
        "outline": [
            {
                "level": "h2",
                "title": "Why it matters",
                "intent": "Establish urgency",
                "keywords": "ROI, timeline",
                "reader_question": "What do I risk by waiting?",
                "content_slant": "persuade",
                "must_include": "one concrete stat",
                "target_words": 200,
                "cta": "Book a call",
            }
        ]
    })
    instr = template_structure_instruction(raw)
    assert instr
    assert "urgency" in instr.lower() or "Establish" in instr
    assert "ROI" in instr or "timeline" in instr
    assert "200" in instr
    assert "Book a call" in instr


def test_outline_metadata_round_trip():
    rows = [
        {
            "level": "h2",
            "title": "Intro",
            "intent": "Hook",
            "target_words": "150",
            "reader_question": "Who is this for?",
        }
    ]
    dumped = rows_to_structure_json(rows)
    parsed = json.loads(dumped)
    assert parsed["outline"][0]["target_words"] == 150
    assert parsed["outline"][0]["intent"] == "Hook"
    back, adv = try_parse_outline_rows(dumped)
    assert adv is None
    assert back[0]["title"] == "Intro"
    assert back[0]["intent"] == "Hook"
    assert back[0]["target_words"] == "150"


def test_outline_entry_from_row_skips_bad_target_words():
    assert outline_entry_from_row({"level": "h2", "title": "X", "target_words": "nope"}) == {"level": "h2", "title": "X"}
