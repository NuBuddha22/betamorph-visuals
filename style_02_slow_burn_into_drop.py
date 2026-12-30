"""Style 2: Slow burn into drop.

Ready-made style preset: energy-scaled or uniform cutting, spectral band
mapping, phrase-level modes, velocity coupling, and off-beat breathing.

Run:
    python style_02_slow_burn_into_drop.py --audio song.mp3 --art ./art --out out.mp4
"""

from style_engine import run_style

if __name__ == "__main__":
    run_style("slow_burn_into_drop")
