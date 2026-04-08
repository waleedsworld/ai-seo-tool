"""Text analysis utilities for readability and content quality."""

import re
import math


def calculate_readability(text):
    """Calculate readability metrics."""
    try:
        import textstat
        return {
            "flesch_reading_ease": textstat.flesch_reading_ease(text),
            "flesch_kincaid_grade": textstat.flesch_kincaid_grade(text),
            "gunning_fog": textstat.gunning_fog(text),
            "smog_index": textstat.smog_index(text),
            "coleman_liau_index": textstat.coleman_liau_index(text),
            "automated_readability_index": textstat.automated_readability_index(text),
            "dale_chall_readability_score": textstat.dale_chall_readability_score(text),
            "reading_time_seconds": textstat.reading_time(text, ms_per_char=14.69),
            "syllable_count": textstat.syllable_count(text),
            "lexicon_count": textstat.lexicon_count(text),
            "sentence_count": textstat.sentence_count(text),
            "avg_sentence_length": textstat.avg_sentence_length(text),
        }
    except ImportError:
        return _basic_readability(text)
    except Exception:
        # textstat can raise on numeric/product tokens like "365";
        # fall back instead of breaking the SEO assistant.
        return _basic_readability(text)


def _basic_readability(text):
    """Fallback readability without textstat."""
    words = text.split()
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]
    word_count = len(words)
    sentence_count = max(1, len(sentences))
    avg_sentence_length = word_count / sentence_count

    # Simple Flesch approximation
    syllables = sum(_count_syllables(w) for w in words)
    avg_syllables = syllables / max(1, word_count)
    flesch = 206.835 - (1.015 * avg_sentence_length) - (84.6 * avg_syllables)

    return {
        "flesch_reading_ease": round(flesch, 2),
        "lexicon_count": word_count,
        "sentence_count": sentence_count,
        "avg_sentence_length": round(avg_sentence_length, 2),
    }


def _count_syllables(word):
    """Simple syllable counter."""
    word = word.lower().strip(".,!?;:")
    if len(word) <= 3:
        return 1
    vowels = "aeiou"
    count = 0
    prev_vowel = False
    for char in word:
        is_vowel = char in vowels
        if is_vowel and not prev_vowel:
            count += 1
        prev_vowel = is_vowel
    if word.endswith("e"):
        count -= 1
    return max(1, count)


def analyze_content_quality(text):
    """Analyze overall content quality."""
    words = text.split()
    word_count = len(words)
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if s.strip()]
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]

    # Unique words ratio (vocabulary richness)
    unique_words = len(set(w.lower() for w in words))
    vocabulary_richness = unique_words / max(1, word_count)

    # Average paragraph length
    avg_paragraph_length = word_count / max(1, len(paragraphs))

    # Find long sentences (>25 words)
    long_sentences = [s for s in sentences if len(s.split()) > 25]

    # Transition words
    transition_words = [
        "however", "therefore", "furthermore", "moreover", "additionally",
        "consequently", "nevertheless", "meanwhile", "specifically",
        "for example", "in addition", "on the other hand", "as a result",
        "in conclusion", "first", "second", "third", "finally",
    ]
    transition_count = sum(1 for tw in transition_words if tw in text.lower())

    return {
        "word_count": word_count,
        "sentence_count": len(sentences),
        "paragraph_count": len(paragraphs),
        "unique_words": unique_words,
        "vocabulary_richness": round(vocabulary_richness, 3),
        "avg_sentence_length": round(word_count / max(1, len(sentences)), 1),
        "avg_paragraph_length": round(avg_paragraph_length, 1),
        "long_sentences_count": len(long_sentences),
        "transition_words_count": transition_count,
        "has_questions": "?" in text,
        "has_lists": bool(re.search(r'<[uo]l', text) or re.search(r'^\s*[-*•]', text, re.MULTILINE)),
    }


def extract_entities(text):
    """Simple named entity extraction (locations, brands, etc)."""
    # Basic pattern matching for common UAE entities
    uae_patterns = {
        "emirates": ["Dubai", "Abu Dhabi", "Sharjah", "Ajman", "Umm Al Quwain", "Ras Al Khaimah", "Fujairah"],
        "currency": ["AED", "dirham", "dirhams"],
    }

    found = {}
    for category, terms in uae_patterns.items():
        found[category] = [t for t in terms if t.lower() in text.lower()]

    return found

