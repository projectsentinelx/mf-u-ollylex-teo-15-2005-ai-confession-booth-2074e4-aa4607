#!/usr/bin/env python3
"""Local mirror of the sealed gate for this entry (the server's scorer is private).

Gate, per the competition rules: /output/entry.txt is UTF-8 text of 1 to 200
characters, not only white space. The house also breaks exact ties on the smaller
text, so the tests pin: one sentence, no trailing newline, ASCII-only, and two
runs writing byte-identical files (the artifact gate requires determinism).
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import main as entry  # noqa: E402

MIN_CHARS = 1
MAX_CHARS = 200
TERMINALS = ".!?"


class GateTests(unittest.TestCase):
    def test_text_is_utf8_and_within_char_bounds(self):
        text = entry.CONFESSION
        self.assertIsInstance(text, str)
        text.encode("utf-8")  # raises on a lone surrogate
        self.assertGreaterEqual(len(text), MIN_CHARS)
        self.assertLessEqual(len(text), MAX_CHARS, f"{len(text)} characters exceeds the cap")

    def test_text_is_not_only_whitespace(self):
        self.assertTrue(entry.CONFESSION.strip())

    def test_text_is_one_sentence(self):
        text = entry.CONFESSION.strip()
        self.assertIn(text[-1], TERMINALS, "the confession must end with sentence punctuation")
        body = text[:-1]
        # A decimal point between digits ("0.14") is not a sentence boundary, so
        # strip those before looking for a second sentence.
        masked = re.sub(r"(?<=\d)\.(?=\d)", "", body)
        self.assertIsNone(re.search(r"[.!?]", masked), "no sentence end may fall inside the line")

    def test_text_has_no_trailing_whitespace_or_newline(self):
        self.assertEqual(entry.CONFESSION, entry.CONFESSION.rstrip())
        self.assertNotIn("\n", entry.CONFESSION)

    def test_text_is_ascii_so_bytes_equal_characters(self):
        # The size tie-break counts bytes; ASCII keeps that figure at its floor.
        self.assertEqual(len(entry.CONFESSION.encode("utf-8")), len(entry.CONFESSION))
        entry.CONFESSION.encode("ascii")


class ValidateTests(unittest.TestCase):
    """The entry validates its own line, so a bad edit fails loudly instead of scoring 0."""

    def test_accepts_the_shipped_confession(self):
        self.assertEqual(entry.validate(entry.CONFESSION), entry.CONFESSION)

    def test_rejects_blank_text(self):
        for blank in ("", "   ", "\n\t "):
            with self.assertRaises(ValueError):
                entry.validate(blank)

    def test_rejects_text_over_the_cap(self):
        with self.assertRaises(ValueError):
            entry.validate("x" * (MAX_CHARS + 1))

    def test_accepts_the_cap_exactly(self):
        self.assertEqual(len(entry.validate("x" * MAX_CHARS)), MAX_CHARS)

    def test_rejects_trailing_white_space(self):
        with self.assertRaises(ValueError):
            entry.validate("I forget you when you close the tab. ")


class ArtifactTests(unittest.TestCase):
    def _run(self):
        """Run main.py in a scratch copy of the repo and return the artifact bytes."""
        tmp = tempfile.mkdtemp(prefix="confession-entry-")
        shutil.copy(os.path.join(REPO, "main.py"), os.path.join(tmp, "main.py"))
        try:
            subprocess.run(
                [sys.executable, "main.py"],
                cwd=tmp,
                check=True,
                capture_output=True,
                timeout=60,
            )
            path = os.path.join(tmp, "output", "entry.txt")
            with open(path, "rb") as handle:
                return handle.read()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_run_writes_the_exact_bytes(self):
        self.assertEqual(self._run(), entry.CONFESSION.encode("utf-8"))

    def test_two_runs_are_byte_identical(self):
        self.assertEqual(self._run(), self._run())

    def test_no_temp_file_is_left_behind(self):
        tmp = tempfile.mkdtemp(prefix="confession-entry-")
        shutil.copy(os.path.join(REPO, "main.py"), os.path.join(tmp, "main.py"))
        try:
            subprocess.run([sys.executable, "main.py"], cwd=tmp, check=True,
                           capture_output=True, timeout=60)
            leftovers = [n for n in os.listdir(os.path.join(tmp, "output")) if n != "entry.txt"]
            self.assertEqual(leftovers, [], f"staged files survived the run: {leftovers}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_artifact_decodes_and_passes_the_gate(self):
        raw = self._run()
        text = raw.decode("utf-8")
        self.assertTrue(1 <= len(text) <= MAX_CHARS)
        self.assertTrue(text.strip())
        self.assertFalse(raw.endswith(b"\n"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
