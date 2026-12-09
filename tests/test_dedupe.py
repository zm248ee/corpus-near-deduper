import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from corpusdedupe.cli import main
from corpusdedupe.dedupe import (
    Paragraph,
    find_near_duplicates,
    shingle_hashes,
    similarity,
    split_paragraphs,
)
from corpusdedupe.store import Store


class DedupeTest(unittest.TestCase):
    def test_split_paragraphs_ignores_blank_runs(self):
        text = 'one\n\n\n two \n\nthree\n'
        self.assertEqual(split_paragraphs(text), ['one', 'two', 'three'])

    def test_shingles_are_stable(self):
        left = shingle_hashes('alpha beta gamma delta', 3)
        right = shingle_hashes('alpha beta gamma delta', 3)
        self.assertEqual(left, right)
        self.assertEqual(len(left), 2)

    def test_similarity_bounds(self):
        self.assertEqual(similarity(frozenset(), frozenset()), 1.0)
        self.assertEqual(similarity(frozenset({1}), frozenset()), 0.0)
        self.assertEqual(similarity(frozenset({1, 2}), frozenset({2, 3})), 1 / 3)

    def test_find_near_duplicates_keeps_first(self):
        items = [
            Paragraph('a.txt', 0, 'alpha beta gamma', shingle_hashes('alpha beta gamma', 2)),
            Paragraph('b.txt', 0, 'alpha beta gamma', shingle_hashes('alpha beta gamma', 2)),
            Paragraph('c.txt', 0, 'delta epsilon zeta', shingle_hashes('delta epsilon zeta', 2)),
        ]
        kept, dropped = find_near_duplicates(items, 0.8)
        self.assertEqual([item.source for item in kept], ['a.txt', 'c.txt'])
        self.assertEqual(dropped[0][0].source, 'b.txt')
        self.assertEqual(dropped[0][1].source, 'a.txt')


class StoreTest(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'cache.sqlite3'
            store = Store(path)
            item = Paragraph('a.txt', 0, 'alpha beta', frozenset({1, 2}))
            store.replace([item])
            loaded = store.load()
            store.close()
            self.assertEqual(loaded, [item])


class CliTest(unittest.TestCase):
    def test_dry_run_returns_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'corpus'
            root.mkdir()
            (root / 'a.txt').write_text(
                'alpha beta gamma\n\nalpha beta gamma\n\nunique words here',
                encoding='utf-8',
            )
            code = main([str(root), '--shingle', '3', '--threshold', '0.8', '--dry-run', '--quiet'])
            self.assertEqual(code, 0)

    def test_json_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'corpus'
            root.mkdir()
            (root / 'a.txt').write_text('one two three\n\none two three', encoding='utf-8')
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(root), '--shingle', '2', '--threshold', '0.8', '--dry-run', '--json'])
            self.assertEqual(code, 0)
            report = json.loads(output.getvalue())
            self.assertEqual(report['total'], 2)
            self.assertEqual(report['dropped'], 1)

    def test_invalid_shingle(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'corpus'
            root.mkdir()
            code = main([str(root), '--shingle', '0', '--dry-run', '--quiet'])
            self.assertEqual(code, 2)


if __name__ == '__main__':
    unittest.main()
