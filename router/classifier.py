"""Heuristic prompt categorizer. Zero cost, deterministic. Only needs to
recognize the two local-eligible categories (extraction, classification);
everything else -> "other" -> escalate. Ambiguity defaults to "other" so
uncertain prompts go to DeepSeek (protects the accuracy gate)."""
import re

_EXTRACTION_SIGNALS = (
    "as json", "respond with only the json", "extract the", "in yyyy-mm-dd",
    'with key "', "with keys ",
)
_CLASSIFICATION_SIGNALS = (
    "classify", "sentiment", "spam or not spam", "positive, negative, or neutral",
    "question, statement, or command",
)
_CODING_SIGNALS = ("in python", "print(", "what does", "output?")


def categorize(prompt: str) -> str:
    p = prompt.lower()
    # Order matters. Coding checked before extraction/classification because a
    # code question may contain other keywords; the Python signal is specific.
    if any(sig in p for sig in _CODING_SIGNALS):
        return "coding"
    if any(sig in p for sig in _EXTRACTION_SIGNALS):
        return "extraction"
    if any(sig in p for sig in _CLASSIFICATION_SIGNALS):
        return "classification"
    # Math: numeric-answer questions that aren't code/extraction/classification.
    # "answer with only the number" is the template signal; reasoning uses "name"
    # or yes/no instead, so it correctly falls through to "other" (paid).
    if "answer with only the number" in p:
        return "math"
    return "other"
