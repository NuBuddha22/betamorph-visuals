"""Technique 20: Ghost frame echo.

Faded afterimage of the downbeat frame trails image motion.

Run:
    python tech_20_ghost_echo.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("ghost_echo")
