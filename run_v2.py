#!/usr/bin/env python3
"""BTSD Day 28 V2: local reports and verification, built on unchanged V1."""
import argparse, math, re, tempfile
from pathlib import Path
from datetime import datetime
from src.btsd.pipeline import run
from src.btsd.review import enhance


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode', required=True, choices=['synthetic','real'])
    p.add_argument('--data', type=Path, default=Path('student_pack'))
    p.add_argument('--group', required=True)
    p.add_argument('--out', type=Path)
    p.add_argument('--weights', default='1,1,1,2,2')
    p.add_argument('--weight-reason', default='Ví dụ trong guide: class 4–5 trọng số 2, còn lại 1; chưa xác nhận lý do của nhóm.')
    p.add_argument('--triage', type=Path, help='Export manually reviewed from official UI')
    p.add_argument('--fixes', type=Path, help='Export from official UI; never applied by this tool')
    p.add_argument('--submission-dir', type=Path, help='Optional official repo to check structure, read-only')
    p.add_argument('--expected-members', type=int, choices=[4,5])
    a=p.parse_args()
    try:
        if not re.fullmatch(r'[A-Za-z0-9_-]{2,24}',a.group): raise ValueError('Mã nhóm không hợp lệ.')
        weights=[float(x) for x in a.weights.split(',')]
        if len(weights)!=5 or not all(math.isfinite(w) and w>0 for w in weights): raise ValueError('Cần 5 trọng số dương hữu hạn.')
        pack=a.data.resolve(); out=(a.out or Path('../Day28_BTSD_results')/a.mode/datetime.now().strftime('%Y%m%d-%H%M%S-%f')).resolve()
        if out.exists() or out==pack or pack in out.parents or out in pack.parents: raise ValueError('Output phải mới và tách khỏi pack.')
        repo=Path(__file__).resolve().parent
        if out==repo or repo in out.parents: raise ValueError('Output V2 phải nằm ngoài repo code để tránh commit dữ liệu.')
        out.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='.btsd-v2-',dir=out.parent) as tmp:
            work=Path(tmp)/'results'
            run(pack,work,a.mode,a.group,weights,a.weight_reason)
            checks=enhance(pack,work,a.triage,a.fixes,a.submission_dir,a.expected_members,a.weight_reason,weights)
            work.rename(out)
        print('Results:',out)
        print('Dashboard:',out/'dashboard.html')
        print('Inspector (LOCAL ONLY):',out/'inspector_LOCAL_ONLY.html')
        print('Review:',checks['triage']['status'],'| Fixes:',checks['fixes']['status'])
    except (ValueError,OSError,ImportError,KeyError,RuntimeError,TypeError) as e:
        p.exit(1,f'ERROR: {e}\n')

if __name__=='__main__': main()
