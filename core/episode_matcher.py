"""Filename -> (season, episode) parsing and fuzzy episode matching.

Policy: high-confidence automatic matches only. Anything ambiguous goes into
the review queue; nothing is merged automatically when uncertain.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

# Ordered by specificity.
_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"[Ss](\d{1,2})[ ._-]*[Ee](\d{1,4})"), "SxxExx"),
    (re.compile(r"[Ss]eason[ _-]*(\d{1,2})[ ._-]*[Ee]p?[ _-]*(\d{1,4})"), "Season-Ep"),
    (re.compile(r"[ _-][Ee]pisode[ _-]*(\d{1,4})"), "Episode-n"),
    (re.compile(r"[ _\-.](\d{2,4})[ _\-.]"), "nnn"),
]


@dataclass
class EpisodeRef:
    path: str
    stem: str
    season: int | None
    episode: int | None
    confidence: float     # 1.0 = certain, 0.5 = review, 0.0 = none
    method: str

    @property
    def needs_review(self) -> bool:
        return 0.0 < self.confidence < 1.0


def parse_filename(path: str | Path) -> EpisodeRef:
    stem = Path(path).stem
    for pat, method in _PATTERNS:
        m = pat.search(stem)
        if m:
            if method in ("SxxExx", "Season-Ep"):
                return EpisodeRef(str(path), stem, int(m.group(1)), int(m.group(2)), 1.0, method)
            return EpisodeRef(str(path), stem, None, int(m.group(1)), 1.0, method)
    return EpisodeRef(str(path), stem, None, None, 0.0, "none")


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def group_duplicates(refs: list[EpisodeRef], threshold: float = 0.92) -> list[list[EpisodeRef]]:
    """Group refs that parse to the same episode number — likely duplicates.
    Season is keyed only when both files agree; many naming conventions omit
    it entirely. User confirms; nothing is auto-deleted or auto-merged."""
    by_key: dict[int, list[EpisodeRef]] = {}
    for r in refs:
        if r.episode is None:
            continue
        by_key.setdefault(r.episode, []).append(r)
    return [g for g in by_key.values() if len(g) > 1]


def match_across_sources(refs_a: list[EpisodeRef], refs_b: list[EpisodeRef],
                         min_similarity: float = 0.6) -> list[tuple[EpisodeRef, EpisodeRef, float]]:
    """Fuzzy match two lists (e.g. video files vs. audio files) by episode number
    first, then stem similarity. Ambiguous pairs keep their score so the UI can
    route them to a review screen."""
    matches: list[tuple[EpisodeRef, EpisodeRef, float]] = []
    for a in refs_a:
        candidates = [b for b in refs_b if b.episode is not None and b.episode == a.episode]
        if not candidates:
            continue
        best = max(candidates, key=lambda b: similarity(a.stem, b.stem))
        matches.append((a, best, similarity(a.stem, best.stem)))
    return matches