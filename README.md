# corpus-near-deduper

Paragraph-level near-duplicate filter for plain text corpora. It shingles tokens, hashes each window with BLAKE2b, and keeps the first paragraph whose Jaccard overlap with an earlier paragraph is below the threshold.

## Quick start

python -m corpusdedupe.cli corpus/ --shingle 5 --threshold 0.9

The default cache lives in `.corpusdedupe.sqlite3` in the working directory. Pass `--dry-run` to inspect a run without updating it.

## Flags

| Flag | Default | Behavior |
| --- | --- | --- |
| `corpus` | required | Directory scanned recursively for `.txt`, `.md`, and `.markdown` files. |
| `--shingle N` | `5` | Token window size used for each shingle hash. |
| `--threshold F` | `0.9` | Jaccard cutoff in the range `0.0` to `1.0`. |
| `--db PATH` | `.corpusdedupe.sqlite3` | SQLite cache of kept paragraphs and shingles. |
| `--json` | off | Print a JSON report instead of the summary line. |
| `--quiet` | off | Suppress the human-readable summary. |
| `--dry-run` | off | Read the cache but do not write kept paragraphs back. |

## Sample

Input `corpus/notes.txt`:

```text
Retries should use exponential backoff.
Retries should use exponential backoff.
The worker drains the queue before shutdown.
```

Run:

python -m corpusdedupe.cli corpus/ --shingle 4 --threshold 0.8

Output:

kept 2 of 3 paragraphs; dropped 1

JSON mode adds the dropped source and paragraph numbers:

python -m corpusdedupe.cli corpus/ --json --dry-run

## Tests

python -m unittest discover -s tests -v

The test suite uses temporary directories and never touches the repository cache.
