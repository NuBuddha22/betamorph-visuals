"""Technique 14: Root note to color temperature.

Maps the bass root frequency to hue, harmonics drift slightly.

Run:
    python tech_14_root_color.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("root_color")
