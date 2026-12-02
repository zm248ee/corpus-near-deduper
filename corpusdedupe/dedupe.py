'''Shingle based near duplicate detection.'''
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

TOKEN_RE = re.compile(r'[a-z0-9]+')


@dataclass(frozen=True)
class Paragraph:
    source: str
    ordinal: int
    text: str
    shingles: frozenset[int]


def tokens(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def _digest(value: str) -> int:
    data = value.encode('utf-8')
    return int.from_bytes(hashlib.blake2b(data, digest_size=8).digest(), 'big')


def shingle_hashes(text: str, size: int) -> frozenset[int]:
    words = tokens(text)
    if not words:
        return frozenset()
    if len(words) < size:
        windows = [' '.join(words)]
    else:
        windows = [' '.join(words[i:i + size]) for i in range(len(words) - size + 1)]
    return frozenset(_digest(window) for window in windows)


def similarity(left: frozenset[int], right: frozenset[int]) -> float:
    if not left and not right:
        return 1.0
    if not left or not right:
        return 0.0
    union = len(left | right)
    return len(left & right) / union if union else 0.0


def split_paragraphs(text: str) -> list[str]:
    normalized = text.replace('\r\n', '\n').replace('\r', '\n')
    chunks = re.split(r'\n\s*\n', normalized)
    return [chunk.strip() for chunk in chunks if chunk.strip()]


def find_near_duplicates(
    paragraphs: list[Paragraph], threshold: float
) -> tuple[list[Paragraph], list[tuple[Paragraph, Paragraph]]]:
    kept: list[Paragraph] = []
    dropped: list[tuple[Paragraph, Paragraph]] = []
    for item in paragraphs:
        match = None
        for prior in kept:
            if similarity(item.shingles, prior.shingles) >= threshold:
                match = prior
                break
        if match is None:
            kept.append(item)
        else:
            dropped.append((item, match))
    return kept, dropped
