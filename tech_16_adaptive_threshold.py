"""Technique 16: Adaptive onset threshold.

Threshold rises in loud sections and falls in quiet ones.

Run:
    python tech_16_adaptive_threshold.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("adaptive_threshold")
