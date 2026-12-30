"""Technique 15: Bar-level drift path with accent interrupts.

Slow rotation per 4-bar phrase, hard jumps on accent beats.

Run:
    python tech_15_phrase_drift.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("phrase_drift")
