"""Read-only reporting layer; uses official evalkit without replacing its matching or metrics."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import hashlib
import json
import math
import tempfile
import numpy as np

METRICS = ('tp', 'n_gt', 'n_pred', 'fn', 'fp', 'idsw', 'frag')
VERSIONS = ('v1', 'v2')


def ratio(a, b):
    return a / b if b else None


def pct(v):
    return 'N/A' if v is None else f'{v * 100:.2f}%'


def pair(a, b):
    return f'{a:g}/{b:g} ({pct(ratio(a, b))})'


def metrics(c):
    return {**{k: int(c[k]) for k in METRICS}, 'recall': ratio(c['tp'], c['n_gt']), 'precision': ratio(c['tp'], c['n_pred'])}


def csv_write(path, rows, fields=None):
    fields = fields or list(rows[0])
    with path.open('w', encoding='utf-8', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=fields)
        wr.writeheader()
        wr.writerows(rows)


def js_read(path, marker):
    text = path.read_text(encoding='utf-8').strip()
    _, m, payload = text.partition(marker)
    if not m or not payload.endswith(';'):
        raise ValueError(f'Invalid JavaScript data: {path.name}')
    return json.loads(payload[:-1])


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def slice_masks(seq):
    L = seq['labels']; fr = L['frame']; dist = np.hypot(L['box'][:, 0], L['box'][:, 1]); n = seq['n_frames']
    points = np.array([seq['support'].get(('label', int(f), int(i)), (np.nan, np.nan))[0] for f, i in zip(fr, L['id'])], float)
    near = np.zeros(len(fr), bool)
    for g in seq['gaps']:
        near |= (fr >= g-2) & (fr <= g+1)
    out = {'class': {str(c): L['cls'] == c for c in range(1, 6)},
           'distance_m': {'0–<10': dist < 10, '10–<20': (dist >= 10) & (dist < 20), '20–<40': (dist >= 20) & (dist < 40), '>=40': dist >= 40},
           'lidar_points': {'<8': points < 8, '8–19': (points >= 8) & (points < 20), '20–39': (points >= 20) & (points < 40), '>=40': points >= 40, 'missing': ~np.isfinite(points)},
           'position': {'first': fr < n//3, 'middle': (fr >= n//3) & (fr < 2*n//3), 'last': fr >= 2*n//3},
           'gap': {'near': near, 'other': ~near}}
    for dimension, masks in out.items():
        if not np.all(np.sum(list(masks.values()), axis=0) == 1):
            raise ValueError(f'Slice partition invalid: {dimension}')
    return out


def compare_report(actual, claimed):
    rows = []
    for v in VERSIONS:
        for scope, c in actual[v].items():
            target = claimed['versions'][v]['pooled'] if scope == 'pooled' else claimed['versions'][v]['per_sequence'].get(scope, {})
            for k, x in c.items():
                y = target.get(k)
                source = 'published'
                if y is None and k in ('fn', 'fp'):
                    total = target.get('n_gt' if k == 'fn' else 'n_pred')
                    tp = target.get('tp')
                    if type(total) is int and type(tp) is int and 0 <= tp <= total:
                        y = total - tp
                        source = 'derived'
                if y is None:
                    source = 'not_available'
                tol = 0.0005 if k in ('recall', 'precision') else 0
                ok = isinstance(y, (int, float)) and x is not None and abs(x-y) <= tol
                rows.append({'version': v, 'scope': scope, 'metric': k, 'measured': x, 'published': y, 'match': ok, 'reference_source': source})
    return rows


def save_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def write_reports(out, mode, actual, slices, weighted, discrepancies, group, reason, timeline):
    banner = f'> Chế độ: **{mode.upper()}**. Tự động tính từ đầu vào; chưa phải kết luận QC đã xác minh.\n\n'
    md = '# T2 – Tái lập số liệu\n\n'+banner+'Giao thức: BEV IoU ≥ 0,3; greedy; không xét class khi matching; cộng tử số/mẫu số rồi chia. IDSW theo lần khớp trước. Nhãn phát không phải ground truth sạch.\n\n'
    md += '| Version | Sequence | Recall TP/Label | Precision TP/Pred | FN | FP | IDSW | Frag |\n|---|---|---|---|---:|---:|---:|---:|\n'
    for v in VERSIONS:
        for s,c in actual[v].items():
            md += f"| {v} | {s} | {pair(c['tp'],c['n_gt'])} | {pair(c['tp'],c['n_pred'])} | {c['fn']} | {c['fp']} | {c['idsw']} | {c['frag']} |\n"
    a,b = actual['v1']['pooled'],actual['v2']['pooled']
    if a['recall'] is not None and b['recall'] is not None:
        md += f"\nRecall v2−v1: {(b['recall']-a['recall'])*100:+.2f} điểm %. IDSW: {b['idsw']-a['idsw']:+d}.\n"
    bad = [r for r in discrepancies if not r['match']]
    md += f'\nĐối chiếu thẻ công bố: {len(discrepancies)-len(bad)}/{len(discrepancies)} trường khớp (tolerance tỷ lệ 0,05 điểm %).\n'
    direct = [r for r in discrepancies if r['reference_source'] == 'published']
    derived = [r for r in discrepancies if r['reference_source'] == 'derived']
    md += f"- Công bố trực tiếp: {sum(r['match'] for r in direct)}/{len(direct)} khớp.\n"
    md += f"- Suy ra từ số đếm công bố (FN/FP): {sum(r['match'] for r in derived)}/{len(derived)} khớp.\n"
    for r in bad:
        md += f"- {r['version']} {r['scope']} {r['metric']}: tính {r['measured']}, công bố {r['published']}; cần kiểm giao thức/dữ liệu.\n"
    (out/'metrics_repro.md').write_text(md, encoding='utf-8')
    md = '# T3 – Cắt lát và thời gian\n\n'+banner+'Khoảng cách = hypot(x,y); gần gap = frame g−2..g+1, với g là frame ngay sau khoảng đứt; các nhóm còn lại là phần bù. Các chiều cắt khác nhau có thể chồng lấp; không cộng tổn thất qua các chiều.\n\n| Scope | Dimension | Slice | V1 TP/Label | V2 TP/Label | Δ điểm % | Δ TP |\n|---|---|---|---|---|---:|---:|\n'
    for r in slices:
        if r['scope'] != 'pooled': continue
        d = r['delta_pp']; d = 'N/A' if d is None else f'{d:+.2f}'
        md += f"| {r['scope']} | {r['dimension']} | {r['slice']} | {pair(r['v1_tp'],r['n_gt'])} | {pair(r['v2_tp'],r['n_gt'])} | {d} | {r['delta_tp']:+d} |\n"
    md += '\nChi tiết từng sequence: `slices.csv`. Lát có ít mẫu phải được diễn giải thận trọng.\n\n## Lát đáng kiểm tra\n'
    for dim in sorted({r['dimension'] for r in slices}):
        candidates = [r for r in slices if r['scope']=='pooled' and r['dimension']==dim and r['n_gt']]
        if not candidates: continue
        r = min(candidates,key=lambda x:x['delta_tp']); md += f"- {dim}/{r['slice']}: ΔTP {r['delta_tp']:+d}, {r['n_gt']} hộp nhãn. Đây là ứng viên kiểm tra, không phải nguyên nhân.\n"
    md += '\n## Thời gian\n\nCác frame có nhiều track nhãn bị miss nhất ở v2 (chỉ lỗi miss, không phải toàn bộ lỗi):\n\n| Sequence | Frame | V1 miss | V2 miss | Label | Gần gap |\n|---|---:|---:|---:|---:|---|\n'
    for r in sorted(timeline,key=lambda x:(-x['v2_fn'],x['sequence'],x['frame']))[:10]:
        md += f"| {r['sequence']} | {r['frame']} | {r['v1_fn']} | {r['v2_fn']} | {r['n_gt']} | {r['near_gap']} |\n"
    (out/'slices.md').write_text(md,encoding='utf-8')
    md = '# T6 – Weighted Recall\n\n'+banner+f'Lý do trọng số (cần nhóm xác nhận): {reason}\n\n| Version | Class | Weight | TP | Label | Weighted TP | Weighted Label |\n|---|---|---:|---:|---:|---:|---:|\n'
    for r in weighted:
        md += f"| {r['version']} | {r['class']} | {r['weight'] if r['weight'] is not None else '—'} | {r['tp']} | {r['n_gt']} | {r['weighted_tp']:g} | {r['weighted_n_gt']:g} |\n"
    for r in weighted:
        if r['class']=='ALL':
            md += f"\n- {r['version']}: weighted recall {pair(r['weighted_tp'],r['weighted_n_gt'])}; ordinary recall {pair(r['tp'],r['n_gt'])}; IDSW {actual[r['version']]['pooled']['idsw']}."
    md += '\n\nKhông quy phần giảm recall cho từng nguyên nhân nếu chưa có thiết kế đối chứng.\n'
    (out/'weighted_recall.md').write_text(md,encoding='utf-8')


def run(pack, out, mode, group, weights, reason):
    from evalkit import SEQS, load_seq, match_all, count_seq, build_episodes, sample
    from check_setup import check_pack
    pack, out = pack.resolve(), out.resolve()
    if out == pack or pack in out.parents or out in pack.parents:
        raise ValueError('Output must be separate from input pack (and not its ancestor).')
    if out.exists(): raise ValueError(f'Output already exists: {out}')
    files = check_pack(pack)
    before = {p.as_posix(): sha256(pack/p) for p in sorted(files)}
    claimed = json.loads((pack/'model_report.json').read_text(encoding='utf-8'))
    synthetic_marker = 'synthetic' in json.dumps(claimed, ensure_ascii=False).lower() or 'giả lập' in json.dumps(claimed, ensure_ascii=False).lower()
    if mode=='real' and synthetic_marker: raise ValueError('Synthetic report marker found. Use --mode synthetic.')
    browser = js_read(pack/'triage_data.js', 'window.D28 = ')
    actual = {v:{} for v in VERSIONS}; totals={v:Counter() for v in VERSIONS}; counts=defaultdict(lambda:[0,0,0]); timeline=[]; all_eps=[]; episodes_v1=[]
    for s in SEQS:
        seqs = {v:load_seq(s,pack,v1=(v=='v1')) for v in VERSIONS}
        l1,l2 = seqs['v1']['labels'],seqs['v2']['labels']
        for k in l1:
            if not np.array_equal(l1[k],l2[k]): raise ValueError(f'{s}: labels differ between versions: {k}')
        if seqs['v2']['n_frames'] != 60: raise ValueError(f'{s}: expected 60 frames')
        if not np.all(np.isfinite(l2['box'])) or np.any(l2['box'][:,3:6] <= 0): raise ValueError(f'{s}: invalid label geometry')
        if len(set(zip(l2['frame'],l2['id']))) != len(l2['id']): raise ValueError(f'{s}: duplicate label frame/ID')
        for v in VERSIONS:
            p=seqs[v]['preds']
            if not np.all(np.isfinite(p['box'])) or np.any(p['box'][:,3:6]<=0): raise ValueError(f'{s}/{v}: invalid prediction geometry')
            if len(set(zip(p['frame'],p['id']))) != len(p['id']): raise ValueError(f'{s}/{v}: duplicate prediction frame/ID')
        matches={v:match_all(seqs[v],0.3) for v in VERSIONS}; matched={v:matches[v]['lab_match']>=0 for v in VERSIONS}
        for v in VERSIONS:
            c=count_seq(seqs[v],matches[v]); actual[v][s]=metrics(c); totals[v].update({k:int(c[k]) for k in METRICS})
        masks=slice_masks(seqs['v2'])
        for dim, mm in masks.items():
            for label, mask in mm.items():
                vals=[int(mask.sum()),int((mask&matched['v1']).sum()),int((mask&matched['v2']).sum())]
                counts[s,dim,label]=vals
                for i,x in enumerate(vals): counts['pooled',dim,label][i]+=x
        for f in range(60):
            m=l2['frame']==f; n=int(m.sum()); t1=int((m&matched['v1']).sum());t2=int((m&matched['v2']).sum())
            timeline.append({'sequence':s,'frame':f,'near_gap':any(g-2<=f<=g+1 for g in seqs['v2']['gaps']),'n_gt':n,'v1_tp':t1,'v2_tp':t2,'v1_fn':n-t1,'v2_fn':n-t2})
        e2=build_episodes(seqs['v2'],matches['v2']); e1=build_episodes(seqs['v1'],matches['v1'])
        if set(e['ep'] for e in e2)!=set(e['ep'] for e in browser['seqs'][s]['episodes']): raise ValueError(f'{s}: evalkit episode IDs differ from official browser data; investigate before sampling.')
        all_eps.extend(e2); episodes_v1.extend(e1)
        print(f'{s}: v1 {pct(actual["v1"][s]["recall"])} | v2 {pct(actual["v2"][s]["recall"])} | {len(e2)} episodes',flush=True)
    for v in VERSIONS: actual[v]['pooled']=metrics(totals[v])
    rows=[]
    for (s,dim,label),(n,a,b) in counts.items():
        rows.append({'scope':s,'dimension':dim,'slice':label,'n_gt':n,'v1_tp':a,'v2_tp':b,'v1_recall':ratio(a,n),'v2_recall':ratio(b,n),'delta_pp':100*(b-a)/n if n else None,'delta_tp':b-a})
    weighted=[]
    for v in VERSIONS:
        for c,w in enumerate(weights,1):
            n,a,b=counts['pooled','class',str(c)];t=a if v=='v1' else b
            weighted.append({'version':v,'class':str(c),'weight':w,'tp':t,'n_gt':n,'weighted_tp':t*w,'weighted_n_gt':n*w,'recall':ratio(t,n)})
        subset=[r for r in weighted if r['version']==v]; nt=sum(r['weighted_n_gt'] for r in subset);tp=sum(r['weighted_tp'] for r in subset)
        weighted.append({'version':v,'class':'ALL','weight':None,'tp':sum(r['tp'] for r in subset),'n_gt':sum(r['n_gt'] for r in subset),'weighted_tp':tp,'weighted_n_gt':nt,'recall':ratio(tp,nt)})
    discrepancy=compare_report(actual,claimed)
    if len({e['ep'] for e in all_eps})!=len(all_eps): raise ValueError('Duplicate episode IDs')
    selected=sample(all_eps,group) if group else []
    if group and len(selected)!=40: raise ValueError('Expected 40 sampled episodes.')
    if group and [e['ep'] for e in selected]!=[e['ep'] for e in sample([e for s in SEQS for e in browser['seqs'][s]['episodes']],group)]: raise ValueError('Sample does not match browser data.')
    evrows=[]
    for e in selected:
        # Match v1 by overlapping error frames, same sequence, type and label track;
        # prediction-side IDs are not comparable across versions.
        overlap=None
        if e['side']=='L':
            overlap=sum(1 for x in episodes_v1 if x['seq']==e['seq'] and x['side']=='L' and x['track']==e['track'] and x['type']==e['type'] and set(x['frames'])&set(e['frames']))
        fields=('ep','seq','type','side','track','f0','f1','n_frames','cls','pts_med','pts_min','dist','near_gap','speed','score','iou','lab_size_jump','lab_yaw_jump','co_eps')
        evrows.append({**{k:e.get(k) for k in fields},'v1_overlapping_same_type_episode_count':overlap,'verification':'PENDING'})
    after={p.as_posix():sha256(pack/p) for p in sorted(files)}
    if before!=after: raise RuntimeError('Input changed while processing; abort.')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.btsd-',dir=out.parent) as tmp:
        t=Path(tmp)/'results';t.mkdir()
        write_reports(t,mode,actual,rows,weighted,discrepancy,group,reason,timeline)
        csv_write(t/'slices.csv',rows);csv_write(t/'weighted_recall.csv',weighted);csv_write(t/'timeline.csv',timeline);csv_write(t/'report_comparison.csv',discrepancy)
        csv_write(t/'metrics.csv',[{'version':v,'scope':s,**c} for v in VERSIONS for s,c in actual[v].items()])
        if group:
            save_json(t/'sample40.json',{'group_code':group.upper(),'version':'v2','iou':0.3,'n_episodes_total':len(all_eps),'sample':[e['ep'] for e in selected]})
            csv_write(t/'evidence_LOCAL_ONLY.csv',evrows)
        save_json(t/'summary.json',{'mode':mode,'protocol':{'iou':0.3,'matching':'official greedy class-agnostic'},'metrics':actual,'weighted_recall':{r['version']:r for r in weighted if r['class']=='ALL'},'episode_types_v2':dict(Counter(e['type'] for e in all_eps)),'episode_count_v2':len(all_eps),'sample_count':len(selected),'report_fields_match':sum(r['match'] for r in discrepancy),'report_fields_total':len(discrepancy),'human_verification':'PENDING','input_sha256':before})
        t.rename(out)
    return actual
