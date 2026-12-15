#!/usr/bin/env python3
"""BTSD Day 28: local, read-only analysis. Run from the official lab repository."""
import argparse
import re
from pathlib import Path
from datetime import datetime
from src.btsd.pipeline import run


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data', type=Path, default=Path('student_pack'))
    p.add_argument('--mode', choices=['synthetic', 'real'], required=True, help='Separate practice and official results.')
    p.add_argument('--group', help='Coach-confirmed group code; omit to skip sample40.')
    p.add_argument('--weights', default='1,1,1,2,2', help='Positive class weights for classes 1..5.')
    p.add_argument('--weight-reason', default='Ví dụ từ guide: class 4–5 có trọng số 2, còn lại 1; nhóm cần xác nhận lý do phù hợp trước khi nộp.')
    p.add_argument('--out', type=Path, help='New output directory, outside the input pack; existing directories rejected.')
    a = p.parse_args()
    if a.group and not re.fullmatch(r'[A-Za-z0-9_-]{2,24}', a.group):
        p.error('Invalid group code (2–24 ASCII letters, digits, _ or -).')
    try:
        w = [float(x) for x in a.weights.split(',')]
        from math import isfinite
        if len(w) != 5 or not all(isfinite(x) and x > 0 for x in w):
            raise ValueError('Expected 5 finite positive class weights.')
        out = a.out or Path('../Day28_BTSD_results') / a.mode / datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        run(a.data, out, a.mode, a.group, w, a.weight_reason)
    except (ValueError, OSError, ImportError, KeyError, RuntimeError) as exc:
        p.exit(1, f'ERROR: {exc}\n')
    print('Results:', out.resolve())


if __name__ == '__main__':
    main()
