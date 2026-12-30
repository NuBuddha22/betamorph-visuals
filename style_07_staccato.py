"""Style 7: Staccato.

Ready-made style preset: energy-scaled or uniform cutting, spectral band
mapping, phrase-level modes, velocity coupling, and off-beat breathing.

Run:
    python style_07_staccato.py --audio song.mp3 --art ./art --out out.mp4
"""

from style_engine import run_style

if __name__ == "__main__":
    run_style("staccato")
