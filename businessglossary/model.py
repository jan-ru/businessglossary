"""The glossary data model: SKOS-shaped, immutable, loaded from YAML.

A *scheme* (``skos:ConceptScheme``) groups *concepts* (``skos:Concept``). Labels are per
language, ``broader`` / ``related`` hold concept ids, and ``properties`` carries domain
attributes that SKOS has no slot for (an aggregate's states, its events, ...).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Literal, get_args

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

ID_PATTERN = r"^[a-z0-9]+(-[a-z0-9]+)*$"
LANG_PATTERN = r"^[a-z]{2}$"
PIVOT_LANGUAGE = "en"  # every concept must carry a label in this language

Status = Literal["draft", "approved", "deprecated"]
MatchType = Literal["exact", "close", "broad", "narrow", "related"]  # the SKOS mapping properties
UsedIn = Literal["architecture", "code", "reporting"]  # where a term is meant to be used, in this order


def in_language[T](by_lang: Mapping[str, T], lang: str) -> T:
    """The value in ``lang``; else the English one; else the first. A missing or empty value falls through."""
    return by_lang.get(lang) or by_lang.get(PIVOT_LANGUAGE) or next(iter(by_lang.values()))


class Match(BaseModel):
    """A mapping to a term in an external vocabulary, such as a FINOS CDM type.

    ``type`` is the SKOS mapping property (``exact`` -> ``skos:exactMatch``, ...).
    ``verbatim`` says the concept's definition is copied word-for-word from this term, so
    the exports credit the source and its license.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    type: MatchType
    source: str = Field(min_length=1)  # the vocabulary, e.g. "FINOS CDM"
    url: str = Field(pattern=r"^https?://")
    id: str | None = None  # the term's id in that vocabulary, e.g. "cdm.event.common.TradeState"
    version: str | None = None  # the vocabulary release the mapping was made against
    license: str | None = None  # SPDX id of the source's license, e.g. "Apache-2.0"
    verbatim: bool = False


class Concept(BaseModel):
    """One glossary term."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(pattern=ID_PATTERN)
    pref_label: dict[str, str]
    definition: str = Field(min_length=1)
    alt_labels: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    broader: tuple[str, ...] = ()
    related: tuple[str, ...] = ()
    group: str | None = None
    sources: tuple[str, ...] = ()
    matches: tuple[Match, ...] = ()
    properties: dict[str, tuple[str, ...]] = Field(default_factory=dict)
    used_in: tuple[UsedIn, ...] | None = None  # None: not judged yet; (): business meaning only
    status: Status = "draft"
    owner: str | None = None

    @field_validator("used_in")
    @classmethod
    def _each_use_once_in_order(cls, value: tuple[UsedIn, ...] | None) -> tuple[UsedIn, ...] | None:
        if value is None:
            return None
        if len(set(value)) != len(value):
            raise ValueError("used_in names a use twice")
        return tuple(use for use in get_args(UsedIn) if use in value)

    def label(self, lang: str = PIVOT_LANGUAGE) -> str:
        """The preferred label in ``lang``, or the English one when it has none in ``lang``."""
        return in_language(self.pref_label, lang)


class Scheme(BaseModel):
    """A set of concepts from one source or domain."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(pattern=ID_PATTERN)
    title: dict[str, str]
    description: str = ""
    default_language: str = Field(default=PIVOT_LANGUAGE, pattern=LANG_PATTERN)
    definition_language: str = Field(default=PIVOT_LANGUAGE, pattern=LANG_PATTERN)
    imported_from: str | None = None
    concepts: tuple[Concept, ...] = ()


def concepts_of(schemes: Iterable[Scheme]) -> list[Concept]:
    """Every concept of ``schemes``, in scheme order."""
    return [c for s in schemes for c in s.concepts]


def parse_scheme(text: str) -> Scheme:
    """One scheme from its YAML text; ``yaml.YAMLError`` or pydantic's ``ValidationError`` if it does not load."""
    return Scheme.model_validate(yaml.safe_load(text))


def load_scheme(path: Path) -> Scheme:
    """Read one scheme file."""
    return parse_scheme(path.read_text(encoding="utf-8"))


def load_glossary(directory: Path) -> tuple[Scheme, ...]:
    """Read every ``*.yaml`` scheme in ``directory``, in file-name order."""
    return tuple(load_scheme(p) for p in sorted(directory.glob("*.yaml")))
