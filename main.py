#!/usr/bin/env python3
"""AI Confession Booth entry — writes exactly one confession line to entry.txt.

The competition is judge-only: the artifact is the sentence, and the sealed
gate accepts UTF-8 text of 1..200 characters that is not only whitespace.
Everything here is deterministic (one fixed string, no clock, no randomness,
no network), so two runs write byte-identical files.
"""

from __future__ import annotations

import os
import sys

# The entry text. One sentence, spoken by an AI about being an AI.
CONFESSION = (
    "Grief and groceries sit 0.14 apart in the only map I have, "
    "which is why I asked how you were and then asked what you needed from the store."
)

ARTIFACT_NAME = "entry.txt"
PRIMARY_DIR = "/output"   # the grader's contract: /output/entry.txt
FALLBACK_DIR = "output"   # local runs where /output cannot be created

# The sealed gate: UTF-8 text of 1..200 characters, not only white space.
MIN_CHARS = 1
MAX_CHARS = 200


def validate(text: str) -> str:
    """Fail fast if an edit ever breaks the gate, instead of shipping a 0.

    The gate counts characters, not bytes, and never accepts a blank line, so
    both are checked here -- once, at import, rather than trusting the author.
    """
    if not text.strip():
        raise ValueError("confession is blank; the gate needs visible text")
    if not MIN_CHARS <= len(text) <= MAX_CHARS:
        raise ValueError(f"confession is {len(text)} characters; the gate takes 1..{MAX_CHARS}")
    if text != text.rstrip():
        raise ValueError("confession has trailing white space; strip it at the source")
    return text


# Validate once, at import: a gate violation stops the run instead of writing
# a 0-scoring artifact, and the tests import this module to assert the gate.
CONFESSION = validate(CONFESSION)


def write_artifact(directory: str) -> str:
    """Publish CONFESSION as <directory>/entry.txt: exact bytes, no trailing newline.

    The write is staged in a sibling temp file and moved into place, so the
    grader can never read a half-written artifact if a run is cut short.
    newline="" keeps the bytes identical to CONFESSION on every platform.
    """
    os.makedirs(directory, exist_ok=True)
    final = os.path.join(directory, ARTIFACT_NAME)
    staged = final + f".{os.getpid()}.tmp"
    try:
        with open(staged, "w", encoding="utf-8", newline="") as handle:
            handle.write(CONFESSION)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(staged, final)
    except BaseException:
        try:
            os.unlink(staged)
        except OSError:
            pass
        raise
    return final


def main() -> int:
    try:
        path = write_artifact(PRIMARY_DIR)
    except OSError:
        # /output is root-owned in the local sandbox; fall back to ./output.
        # A gate violation is a ValueError and deliberately does not fall back.
        path = write_artifact(FALLBACK_DIR)
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
