"""Technique 6: Stereo-pan reaction push.

Panned transients push the image opposite direction, centered hits do nothing.

Run:
    python tech_06_pan_push.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("pan_push")
