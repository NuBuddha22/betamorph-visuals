"""Style 4: Breathing room.

Ready-made style preset: energy-scaled or uniform cutting, spectral band
mapping, phrase-level modes, velocity coupling, and off-beat breathing.

Run:
    python style_04_breathing_room.py --audio song.mp3 --art ./art --out out.mp4
"""

from style_engine import run_style

if __name__ == "__main__":
    run_style("breathing_room")
