"""Read the glossary that ships inside this package.

Other projects depend on ``businessglossary`` and look terms up here instead of keeping
their own copy::

    import businessglossary as bg

    bg.concept("eigen-vermogen").definition
    bg.label("eigen-vermogen", "nl")  # "Eigen vermogen"
"""

from __future__ import annotations

from functools import cache
from pathlib import Path

from businessglossary.model import PIVOT_LANGUAGE, Concept, Scheme, load_glossary

DATA_DIR = Path(__file__).resolve().parent / "glossary"


@cache
def load() -> tuple[Scheme, ...]:
    """Every scheme of the packaged glossary, in file-name order."""
    return load_glossary(DATA_DIR)


@cache
def _index() -> dict[str, Concept]:
    return {c.id: c for s in load() for c in s.concepts}


def concept(concept_id: str) -> Concept:
    """The concept with this id; ``KeyError`` if the glossary has none."""
    try:
        return _index()[concept_id]
    except KeyError:
        raise KeyError(f"no concept {concept_id!r} in the glossary") from None


def label(concept_id: str, lang: str = PIVOT_LANGUAGE) -> str:
    """The concept's preferred label in ``lang``, or in English if it has none in ``lang``."""
    pref = concept(concept_id).pref_label
    return pref.get(lang, pref[PIVOT_LANGUAGE])
