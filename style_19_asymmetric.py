"""Style 19: Asymmetric.

Ready-made style preset: energy-scaled or uniform cutting, spectral band
mapping, phrase-level modes, velocity coupling, and off-beat breathing.

Run:
    python style_19_asymmetric.py --audio song.mp3 --art ./art --out out.mp4
"""

from style_engine import run_style

if __name__ == "__main__":
    run_style("asymmetric")
