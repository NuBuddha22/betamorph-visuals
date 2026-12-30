"""Technique 17: Phase-locked opacity breath.

Opacity oscillates gently with beat phase, never fully transparent.

Run:
    python tech_17_phase_opacity.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("phase_opacity")
