"""Consistency checks the schema alone cannot express.

``validate`` returns a list of problems (empty means valid); it never raises, so a caller
can report them all at once.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterable
from collections.abc import Set as AbstractSet

from businessglossary.model import LANG_PATTERN, PIVOT_LANGUAGE, Concept, Scheme, concepts_of


def _duplicates(what: str, ids: Iterable[str]) -> list[str]:
    """One problem per id used more than once: ``duplicate <what>: x (2 times)``."""
    return [f"duplicate {what}: {i} ({n} times)" for i, n in Counter(ids).items() if n > 1]


def _missing_released(released: AbstractSet[str], ids: set[str]) -> list[str]:
    """One problem per released id that no concept has (finance-tools ADR-141 section 5).

    A released id is an interface other repositories link to: retire a concept by marking it
    ``deprecated``, never by deleting it.
    """
    return [f"released id {i!r} is missing: keep it and mark it deprecated" for i in sorted(set(released) - ids)]


def _label_problems(concept: Concept) -> list[str]:
    problems = []
    langs = [*concept.pref_label, *concept.alt_labels]
    problems += [f"{concept.id}: bad language tag {lang!r}" for lang in langs if not re.match(LANG_PATTERN, lang)]
    if PIVOT_LANGUAGE not in concept.pref_label:
        problems.append(f"{concept.id}: no {PIVOT_LANGUAGE!r} prefLabel")
    problems += [
        f"{concept.id}: empty prefLabel for {lang!r}" for lang, v in concept.pref_label.items() if not v.strip()
    ]
    if concept.status == "approved" and not concept.owner:
        problems.append(f"{concept.id}: approved terms need an owner")
    return problems


def _link_problems(concept: Concept, ids: set[str]) -> list[str]:
    problems = []
    for field in ("broader", "related"):
        for target in getattr(concept, field):
            if target == concept.id:
                problems.append(f"{concept.id}: {field} points at itself")
            elif target not in ids:
                problems.append(f"{concept.id}: {field} -> unknown id {target!r}")
    return problems


def _match_problems(concept: Concept) -> list[str]:
    """A verbatim definition credits exactly one source, with the release and license it came under."""
    verbatim = [m for m in concept.matches if m.verbatim]
    problems = []
    if len(verbatim) > 1:
        problems.append(f"{concept.id}: only one match can be verbatim")
    for m in verbatim:
        problems += [f"{concept.id}: verbatim match needs a {f}" for f in ("version", "license") if not getattr(m, f)]
    return problems


def _labels(concept: Concept) -> set[tuple[str, str]]:
    """Every (language, label) of ``concept``, case and spacing folded."""
    alts = [(lang, label) for lang, labels in concept.alt_labels.items() for label in labels]
    return {(lang, " ".join(label.casefold().split())) for lang, label in [*concept.pref_label.items(), *alts]}


def _shared_labels(concepts: list[Concept]) -> list[str]:
    """A label two concepts share is allowed only when each lists the other in ``related``.

    One word for two concepts is how a context silently reuses another's term; saying so in
    both entries is the acknowledgement (finance-tools ADR-127 section 4, ADR-129 section 3).
    """
    owners: dict[tuple[str, str], list[Concept]] = defaultdict(list)
    for concept in concepts:
        for key in _labels(concept):
            owners[key].append(concept)
    problems = []
    for (lang, label), sharing in owners.items():
        for i, a in enumerate(sharing):
            for b in sharing[i + 1 :]:
                if b.id not in a.related or a.id not in b.related:
                    problems.append(
                        f"{a.id}, {b.id}: share the {lang!r} label {label!r}; each must list the other in related"
                    )
    return problems


def _broader_cycles(concepts: list[Concept]) -> list[str]:
    parents = {c.id: c.broader for c in concepts}
    problems: list[str] = []
    for start, start_parents in parents.items():
        stack, seen = list(start_parents), set()
        while stack:
            node = stack.pop()
            if node == start:
                problems.append(f"{start}: broader cycle")
                break
            if node not in seen:
                seen.add(node)
                stack.extend(parents.get(node, ()))
    return problems


def validate(schemes: tuple[Scheme, ...], released: AbstractSet[str] = frozenset()) -> list[str]:
    """Every problem found across ``schemes``; ``released`` holds the ids of the last release."""
    concepts = concepts_of(schemes)
    ids = {c.id for c in concepts}
    problems = _duplicates("scheme id", (s.id for s in schemes)) + _duplicates("id", (c.id for c in concepts))
    problems += _missing_released(released, ids)
    for concept in concepts:
        problems += _label_problems(concept)
        problems += _link_problems(concept, ids)
        problems += _match_problems(concept)
    return problems + _shared_labels(concepts) + _broader_cycles(concepts)
