"""Technique 1: Drift and snap.

Drifts a few frames behind between hits, snaps back on the downbeat.

Run:
    python tech_01_drift_snap.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("drift_snap")
