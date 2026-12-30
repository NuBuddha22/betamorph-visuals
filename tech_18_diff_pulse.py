"""Technique 18: Difference-frequency subliminal pulse.

Slow scale oscillation from detected bass envelope beating.

Run:
    python tech_18_diff_pulse.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("diff_pulse")
