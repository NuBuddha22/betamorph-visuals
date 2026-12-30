"""Technique 10: Sustain envelope to motion decay.

Long bass notes drift slowly; plucked notes snap back quickly.

Run:
    python tech_10_sustain_decay.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("sustain_decay")
