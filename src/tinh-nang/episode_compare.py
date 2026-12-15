#!/usr/bin/env python3
"""Optional CVAT companion feature: one-click generation of same-label/frame evidence via V2.
Run from repo root. This opens nothing, writes no annotations, and submits nothing.
"""
from pathlib import Path
import subprocess,sys

if __name__=='__main__':
    root=Path(__file__).resolve().parents[2]
    raise SystemExit(subprocess.call([sys.executable,str(root/'run_v2.py'),*sys.argv[1:]],cwd=root))
