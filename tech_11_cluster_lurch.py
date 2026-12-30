"""Technique 11: Transient cluster compound lurch.

Combines transients within 50ms into one diagonal movement.

Run:
    python tech_11_cluster_lurch.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("cluster_lurch")
