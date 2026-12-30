"""Technique 3: Absolute stillness on rests.

Freezes all motion during rests or silence; releases on the next onset.

Run:
    python tech_03_rest_freeze.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("rest_freeze")
