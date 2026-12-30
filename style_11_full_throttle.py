"""Style 11: Full throttle.

Ready-made style preset: energy-scaled or uniform cutting, spectral band
mapping, phrase-level modes, velocity coupling, and off-beat breathing.

Run:
    python style_11_full_throttle.py --audio song.mp3 --art ./art --out out.mp4
"""

from style_engine import run_style

if __name__ == "__main__":
    run_style("full_throttle")
