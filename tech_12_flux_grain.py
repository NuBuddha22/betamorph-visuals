"""Technique 12: Spectral flux to film grain.

Busy sections get heavy grain; clean sections stay pristine.

Run:
    python tech_12_flux_grain.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("flux_grain")
