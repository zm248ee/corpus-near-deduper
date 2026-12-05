'''Command line interface for corpusdedupe.'''
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .dedupe import Paragraph, find_near_duplicates, shingle_hashes, split_paragraphs
from .store import Store

TEXT_SUFFIXES = {'.txt', '.md', '.markdown'}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='corpusdedupe',
        description='Remove near-duplicate paragraphs from a text corpus.',
    )
    parser.add_argument('corpus', type=Path, help='directory to scan recursively')
    parser.add_argument('--shingle', type=int, default=5, help='token window size')
    parser.add_argument('--threshold', type=float, default=0.9, help='Jaccard cutoff')
    parser.add_argument(
        '--db',
        type=Path,
        default=Path('.corpusdedupe.sqlite3'),
        help='SQLite cache path',
    )
    parser.add_argument('--json', action='store_true', dest='as_json', help='emit JSON report')
    parser.add_argument('--quiet', action='store_true', help='suppress summary line')
    parser.add_argument('--dry-run', action='store_true', help='skip cache writes')
    return parser


def iter_text_files(root: Path):
    for path in sorted(root.rglob('*')):
        if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES:
            yield path


def load_paragraphs(root: Path, size: int) -> list[Paragraph]:
    items: list[Paragraph] = []
    for path in iter_text_files(root):
        relative = path.relative_to(root).as_posix()
        text = path.read_text(encoding='utf-8', errors='replace')
        for ordinal, paragraph in enumerate(split_paragraphs(text)):
            items.append(
                Paragraph(relative, ordinal, paragraph, shingle_hashes(paragraph, size))
            )
    return items


def report_dict(total: int, kept: list[Paragraph], dropped) -> dict:
    return {
        'total': total,
        'kept': len(kept),
        'dropped': len(dropped),
        'duplicates': [
            {
                'source': item.source,
                'ordinal': item.ordinal,
                'duplicate_of': match.source,
                'match_ordinal': match.ordinal,
            }
            for item, match in dropped
        ],
    }


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.shingle < 1:
        print('corpusdedupe: --shingle must be at least 1')
        return 2
    if not 0.0 <= args.threshold <= 1.0:
        print('corpusdedupe: --threshold must be between 0.0 and 1.0')
        return 2
    if not args.corpus.is_dir():
        print(f'corpusdedupe: not a directory: {args.corpus}')
        return 2

    store = None if args.dry_run else Store(args.db)
    known = store.load() if store is not None else []
    fresh = load_paragraphs(args.corpus, args.shingle)
    kept, dropped = find_near_duplicates(known + fresh, args.threshold)
    if store is not None:
        store.replace(kept)
        store.close()

    report = report_dict(len(known) + len(fresh), kept, dropped)
    if args.as_json:
        print(json.dumps(report, indent=2, sort_keys=True))
    elif not args.quiet:
        kept_count = report['kept']
        total = report['total']
        dropped_count = report['dropped']
        print(f'kept {kept_count} of {total} paragraphs; dropped {dropped_count}')
    return 0
