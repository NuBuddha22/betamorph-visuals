"""Technique 4: Micro-tempo wobble.

Maps measured tempo drift to a subtle rotational wobble.

Run:
    python tech_04_tempo_wobble.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("tempo_wobble")
