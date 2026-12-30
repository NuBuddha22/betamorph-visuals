"""Technique 7: Spectral tilt to vertical position.

Bass-heavy content sits lower, treble-heavy content rises.

Run:
    python tech_07_tilt_position.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("tilt_position")
