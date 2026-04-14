"""Regression tests for text analysis fallbacks."""

import sys
import types

from utils.text_analysis import calculate_readability


def test_calculate_readability_falls_back_when_textstat_crashes(monkeypatch):
    fake = types.SimpleNamespace()

    def _boom(_text):
        raise KeyError("365")

    fake.flesch_reading_ease = _boom
    fake.flesch_kincaid_grade = _boom
    fake.gunning_fog = _boom
    fake.smog_index = _boom
    fake.coleman_liau_index = _boom
    fake.automated_readability_index = _boom
    fake.dale_chall_readability_score = _boom
    fake.reading_time = _boom
    fake.syllable_count = _boom
    fake.lexicon_count = _boom
    fake.sentence_count = _boom
    fake.avg_sentence_length = _boom

    monkeypatch.setitem(sys.modules, "textstat", fake)

    result = calculate_readability("Boost business with Microsoft 365 solutions.")

    assert "flesch_reading_ease" in result
    assert "sentence_count" in result
    assert result["sentence_count"] >= 1
