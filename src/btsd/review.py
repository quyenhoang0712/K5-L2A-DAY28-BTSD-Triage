"""V2 add-on. No network, no annotation mutation, no automatic causal assignment."""
import csv, json, math, re, html
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from .pipeline import sha256, csv_write, js_read, pct, pair, save_json

CAUSES=('MDL','LBL','SNS','PRC')
FIX_COLS=['op','seq','track','a1','a2','a3','a4']

def read_csv(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))

def read_json(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def check(status, errors=None, **kwargs): return {'status':status,'errors':errors or [],**kwargs}

def validate_triage(path, sample_ids):
    if path is None: return check('PENDING',total=len(sample_ids),valid=0,counts={c:0 for c in CAUSES}),{}
    try: data=read_json(path)
    except (OSError,ValueError) as e: return check('INVALID',[str(e)],total=len(sample_ids),valid=0,counts={c:0 for c in CAUSES}),{}
    if not isinstance(data,list): return check('INVALID',['triage.json phải là danh sách theo export chính thức.'],total=len(sample_ids),valid=0,counts={c:0 for c in CAUSES}),{}
    errors=[]; accepted={}; seen=set(); allowed=set(sample_ids)
    for i,r in enumerate(data,1):
        if not isinstance(r,dict): errors.append(f'Dòng {i}: không phải object'); continue
        ep=r.get('ep'); c=r.get('root_cause'); ev=r.get('evidence')
        if not isinstance(ep,str) or ep not in allowed: errors.append(f'Dòng {i}: episode ngoài mẫu'); continue
        if ep in seen: errors.append(f'Dòng {i}: episode trùng'); accepted.pop(ep,None); continue
        seen.add(ep)
        if c not in CAUSES or not isinstance(ev,str) or not re.search(r'[0-9]',ev): errors.append(f'Dòng {i}: mã hoặc bằng chứng có số không hợp lệ'); continue
        accepted[ep]=r
    counts=Counter(r['root_cause'] for r in accepted.values())
    status='INVALID' if errors else ('COMPLETE_FORMAT' if len(accepted)==len(sample_ids) else 'PARTIAL')
    return check(status,errors,total=len(sample_ids),valid=len(accepted),counts={c:counts[c] for c in CAUSES},note='Kiểm cấu trúc, không xác nhận nguyên nhân đúng.'),accepted

def integer(x):
    if not re.fullmatch(r'[+-]?\d+(?:\.0+)?',x): raise ValueError('cần số nguyên')
    n=int(x.split('.')[0]);
    if abs(n)>9007199254740991: raise ValueError('ID quá lớn')
    return n

def number(x):
    if not re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?',x): raise ValueError('cần số hữu hạn')
    n=float(x)
    if not math.isfinite(n): raise ValueError('cần số hữu hạn')
    return n

def validate_fixes(path, seq_data):
    if path is None: return check('PENDING',rows=0,valid=0)
    try:
        with path.open(encoding='utf-8-sig',newline='') as f:
            rd=csv.DictReader(f,strict=True); rows=list(rd)
            if rd.fieldnames!=FIX_COLS: raise ValueError('Sai header fixes.csv')
    except (OSError,ValueError,csv.Error) as e: return check('INVALID',[str(e)],rows=0,valid=0)
    errors=[]; valid=0; tracks={}; nframes={}
    for s,seq in seq_data.items():
        t=defaultdict(set)
        for f,i in zip(seq['labels']['frame'],seq['labels']['id']): t[int(i)].add(int(f))
        tracks[s]=t; nframes[s]=seq['n_frames']
    for i,r in enumerate(rows,1):
        try:
            if i>30: raise ValueError('vượt 30 thao tác')
            if None in r or any(v is None for v in r.values()): raise ValueError('sai số cột')
            r={k:v.strip() for k,v in r.items()}; s=r['seq']; op=r['op']
            if s not in tracks: raise ValueError('sequence không hợp lệ')
            t=tracks[s]; tid=integer(r['track']); a,b,c,d=[r[f'a{k}'] for k in range(1,5)]
            if tid not in t: raise ValueError('không có track nhãn tại bước này')
            frames=t[tid]
            def frame(x):
                n=integer(x)
                if not 0<=n<nframes[s]: raise ValueError('frame ngoài phạm vi')
                return n
            if op=='delete_label':
                lo,hi=frame(a),frame(b or a)
                if hi<lo or not any(lo<=f<=hi for f in frames): raise ValueError('khoảng xóa không có nhãn')
                remaining={f for f in frames if not lo<=f<=hi}
                if remaining: t[tid]=remaining
                else: del t[tid]
            elif op=='set_size':
                if not all(0<number(x)<=25 for x in (a,b,c)): raise ValueError('kích thước phải trong (0,25]')
            elif op=='set_yaw':
                if frame(a) not in frames or abs(number(b))>2*math.pi: raise ValueError('frame/yaw không hợp lệ')
            elif op=='set_class':
                if not 1<=integer(a)<=5: raise ValueError('class ngoài 1..5')
            elif op=='merge':
                other=integer(a)
                if other==tid or other not in t or frames&t[other]: raise ValueError('merge không hợp lệ hoặc trùng frame')
                t[tid]=frames|t.pop(other)
            elif op=='split':
                cut=frame(a); before={f for f in frames if f<cut}; after=frames-before
                if not before or not after: raise ValueError('điểm tách không nằm giữa track')
                new=30000+i
                if new in t and t[new]&after: raise ValueError('ID mới xung đột frame')
                t[tid]=before; t[new]=t.get(new,set())|after
            else: raise ValueError('thao tác không hợp lệ')
            valid+=1
        except (ValueError,KeyError) as e: errors.append(f'Dòng {i}: {e}')
    return check('INVALID' if errors else 'COMPLETE_FORMAT',errors,rows=len(rows),valid=valid,note='Kiểm cú pháp và trạng thái track; chưa áp dụng sửa nhãn hoặc xác minh LiDAR.')

def build_inspector(pack, sample_ids):
    from evalkit import SEQS,load_seq,match_all,build_episodes
    rows=[]; seq_data={}; totals=Counter()
    for s in SEQS:
        v1=load_seq(s,pack,v1=True); v2=load_seq(s,pack); seq_data[s]=v2
        m1=match_all(v1,.3); m2=match_all(v2,.3); L=v2['labels']; P=v2['preds']; e2=build_episodes(v2,m2); e1=build_episodes(v1,m1)
        a,b=m1['lab_match']>=0,m2['lab_match']>=0
        for name,mask in [('both',a&b),('v1_only',a&~b),('v2_only',~a&b),('neither',~a&~b)]: totals[name]+=int(mask.sum())
        for e in e2:
            if e['ep'] not in sample_ids: continue
            frames=set(e['frames']); side=e['side']; tid=e['track']; selected=[]
            if side=='L': selected=[i for i,(f,t) in enumerate(zip(L['frame'],L['id'])) if int(t)==tid and int(f) in frames]
            else:
                selected=sorted({int(m2['pred_match'][j]) for j,(f,t) in enumerate(zip(P['frame'],P['id'])) if int(t)==tid and int(f) in frames and m2['pred_match'][j]>=0})
            # Only shared label identities are aligned; prediction IDs across versions are not linked.
            detail=[]
            for i in selected:
                f,t=int(L['frame'][i]),int(L['id'][i]); sup=v2['support'].get(('label',f,t)); vals={}
                for ver,seq,M in [('v1',v1,m1),('v2',v2,m2)]:
                    j=int(M['lab_match'][i]); vals[ver]={'matched':j>=0,'pred_id':int(seq['preds']['id'][j]) if j>=0 else None,'iou':round(float(M['pair_iou'][i]),4) if j>=0 else None}
                detail.append({'frame':f,'label_id':t,'label_points':sup[0] if sup else None,**vals})
            overlap=None
            if side=='L': overlap=sum(1 for x in e1 if x['side']=='L' and x['track']==tid and x['type']==e['type'] and frames.intersection(x['frames']))
            prompts=['Đối chiếu BEV với điểm LiDAR và hộp nhãn trước/sau episode.','So cùng hộp nhãn và frame giữa v1/v2; không dùng prediction ID làm định danh xuyên phiên bản.']
            if e.get('near_gap'): prompts.append('PRC: đối chiếu timestamp/ego gap và mật độ lỗi đồng thời với frame khác.')
            if e.get('pts_med') is not None: prompts.append('SNS/LBL: kiểm phân bố điểm, che khuất, khoảng cách và hộp nhãn; ít điểm không đủ kết luận.')
            if e['type'] in ('size','yaw','cls','id'): prompts.append('LBL/MDL: kiểm tính ổn định nhãn và track bằng LiDAR; sai khác dự đoán không chứng minh nhãn sai.')
            if not detail: prompts.append('Không có định danh nhãn chung: cần xác minh trực quan; không suy ra v1 đúng/sai từ ID dự đoán.')
            rows.append({**e,'aligned_label_rows':detail,'v1_same_type_overlap':overlap,'prompts':prompts})
    by={r['ep']:r for r in rows}
    if set(by)!=set(sample_ids): raise ValueError('Inspector không khớp mẫu chính thức')
    return [by[x] for x in sample_ids],seq_data,dict(totals)

def submission_check(root, sample, triage_check, fixes_check, expected):
    if root is None: return check('NOT_REQUESTED',note='Chưa kiểm hồ sơ repo nộp.')
    paths=['TEAM.md','ket-qua/metrics_repro.md','ket-qua/slices.md','ket-qua/triage.json','ket-qua/sample40.json','ket-qua/fixes.csv','report/team/group_report.md','ket-qua/decision.md','ket-qua/present.pdf']
    found={p:(root/p).is_file() and (root/p).stat().st_size>0 for p in paths}; errors=[f'Thiếu hoặc rỗng: {p}' for p,v in found.items() if not v]
    members=list((root/'report/team').glob('*.md')); members=[p for p in members if re.fullmatch(r'[A-Za-z0-9]+_[A-Za-z0-9]+\.md',p.name) and p.name!='group_report.md' and p.stat().st_size>0]
    if len(members) not in ([expected] if expected else [4,5]): errors.append('Số báo cáo cá nhân chưa đúng 4–5 hoặc số đã chỉ định')
    if found['ket-qua/sample40.json']:
        try:
            if read_json(root/'ket-qua/sample40.json')!=sample: errors.append('sample40.json trong repo khác mẫu hiện tại')
        except (OSError,ValueError): errors.append('sample40.json không đọc được')
    if found['ket-qua/present.pdf']:
        with (root/'ket-qua/present.pdf').open('rb') as f:
            if f.read(5)!=b'%PDF-': errors.append('present.pdf không có header PDF')
    if triage_check['status']!='COMPLETE_FORMAT': errors.append('Triage chưa đủ 40 hợp lệ về định dạng')
    if fixes_check['status']!='COMPLETE_FORMAT': errors.append('Fixes chưa hợp lệ về định dạng')
    return check('INCOMPLETE' if errors else 'STRUCTURE_ONLY_PASS',errors,files=found,individual_reports=len(members),note='Không xác minh nội dung, tag, quyền coach, bảo mật Git hoặc điểm chấm.')

CSS='''*{box-sizing:border-box}body{font:15px system-ui,sans-serif;color:#172333;background:#eef2f6;margin:0}main{max-width:1250px;margin:auto;padding:26px}header{background:#14283b;color:white;padding:24px;border-radius:14px}h1{margin:4px 0 8px;font-size:28px}h2{font-size:19px;margin:28px 0 12px}p{line-height:1.55}small,.muted{color:#526478}.notice{background:#fff6e1;border-left:4px solid #b87910;padding:12px;margin:14px 0}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:12px;margin:16px 0}.card{background:white;padding:16px;border:1px solid #d9e1e9;border-radius:12px}.value{font-size:26px;font-weight:700;display:block;margin:5px 0}.table-wrap{overflow:auto;background:white;border:1px solid #d9e1e9;border-radius:10px}table{border-collapse:collapse;width:100%;font-size:13px}th,td{padding:9px 12px;text-align:left;border-bottom:1px solid #e1e7ed;vertical-align:top}th{background:#e5ecf3;white-space:nowrap}tbody tr:nth-child(even){background:#f7f9fb}a{color:#145d99}header a{color:#a8d4ff}nav{display:flex;gap:16px;flex-wrap:wrap;margin-top:12px}.bars{min-width:145px}.bar{height:8px;background:#c9d3df;margin:3px 0;border-radius:2px;overflow:hidden}.bar i{display:block;height:100%;background:#286b9d}.bar.v1 i{background:#8c9bac}.bad{color:#a32e22}.good{color:#166344}button,select,input{font:inherit;padding:8px;border:1px solid #9eb0c1;border-radius:6px;background:white}button{cursor:pointer}.toolbar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:12px 0}details{background:white;border:1px solid #d9e1e9;padding:12px;margin:8px 0;border-radius:8px}summary{cursor:pointer;font-weight:650}code{font-size:12px;overflow-wrap:anywhere}svg{max-width:100%;height:auto} @media print{body{background:white}main{padding:0}header{background:white;color:black}.card,table{break-inside:avoid}}'''

def esc(x): return html.escape('—' if x is None else str(x),quote=True)
def table(headers,rows):
    return '<div class="table-wrap"><table><thead><tr>'+''.join('<th>'+esc(h)+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+esc(x)+'</td>' for x in r)+'</tr>' for r in rows)+'</tbody></table></div>'
def page(title,mode,body):
    return f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; connect-src \'none\'; img-src data:"><title>{esc(title)}</title><style>{CSS}</style></head><body><main><header><small style="color:#bed1e3">BTSD / DAY 28 / LOCAL ONLY</small><h1>{esc(title)}</h1><div>{esc(mode.upper())} · Dữ liệu chưa phải ground truth sạch · Không chia sẻ ngoài nhóm</div></header>{body}<p class="muted">BTSD V2 · offline · dùng evalkit chính thức · không tự sửa nhãn hoặc nộp bài.</p></main></body></html>'
def card(title,val,note=''):
    return f'<div class="card"><small>{esc(title)}</small><span class="value">{esc(val)}</span><small>{esc(note)}</small></div>'
def numpct(x): return pct(float(x)) if x not in ('',None) else 'N/A'

def make_dashboard(out,summary,slices,timeline,checks,totals):
    a,b=[summary['metrics'][v]['pooled'] for v in ('v1','v2')]; wa,wb=[summary['weighted_recall'][v] for v in ('v1','v2')]
    delta=(b['recall']-a['recall'])*100 if a['recall'] is not None and b['recall'] is not None else None
    d='N/A' if delta is None else f'{delta:+.2f} đpt'
    body='<div class="notice">Bản phân tích số liệu tự động. Root cause và sửa nhãn phải được nhóm xác minh; không dùng dashboard này làm ảnh nộp bài.</div><nav><a href="metrics_repro.md">Metrics</a><a href="slices.md">Slices</a><a href="weighted_recall.md">Weighted Recall</a><a href="group_report_DRAFT.md">Bản nháp báo cáo</a><a href="validation.json">Validator</a><a href="inspector_LOCAL_ONLY.html">Inspector nội bộ</a></nav><div class="cards">'
    body+=card('Recall V2',pct(b['recall']),d+' so với V1')+card('Precision V2',pct(b['precision']))+card('IDSW V2',b['idsw'],f"V1: {a['idsw']}")+card('Episode V2',summary['episode_count_v2'],f"Mẫu: {summary['sample_count']}")+card('Triage hợp lệ định dạng',f"{checks['triage']['valid']}/{checks['triage']['total']}",checks['triage']['status'])+card('Đối chiếu công bố',f"{summary['report_fields_match']}/{summary['report_fields_total']}")+ '</div>'
    body+='<h2>01 / Model comparison</h2>'+table(['Scope','V1 Recall','V2 Recall','V1 Precision','V2 Precision','V1 IDSW','V2 IDSW','V1 Frag','V2 Frag'],[(s,pair(x['tp'],x['n_gt']),pair(y['tp'],y['n_gt']),pair(x['tp'],x['n_pred']),pair(y['tp'],y['n_pred']),x['idsw'],y['idsw'],x['frag'],y['frag']) for s,x in summary['metrics']['v1'].items() for y in [summary['metrics']['v2'][s]]])
    body+='<h2>02 / Đối chứng cùng hộp nhãn và frame</h2><div class="cards">'+''.join(card(k,totals.get(key,0)) for k,key in [('Cả hai khớp','both'),('Chỉ V1 khớp','v1_only'),('Chỉ V2 khớp','v2_only'),('Cả hai không khớp','neither')])+'</div><p class="muted">Đây là phân rã thay đổi matching, không phải phân rã nguyên nhân nhân quả.</p>'
    body+='<h2>03 / Slice analytics</h2><p class="muted">Các chiều có thể chồng lấp. Không cộng ΔTP giữa các chiều. V1 màu xám, V2 xanh.</p>'
    for dim in dict.fromkeys(r['dimension'] for r in slices):
        rr=[r for r in slices if r['scope']=='pooled' and r['dimension']==dim]; body+=f'<h3>{esc(dim)}</h3><div class="table-wrap"><table><thead><tr><th>Lát</th><th>V1 TP/Label</th><th>V2 TP/Label</th><th>Recall</th><th>Δ điểm %</th><th>ΔTP</th></tr></thead><tbody>'
        for r in rr:
            a1,b1=r['v1_recall'],r['v2_recall']; bars=''.join(f'<div class="bar {cl}"><i style="width:{float(v or 0)*100:.2f}%"></i></div>' for v,cl in [(a1,'v1'),(b1,'v2')]); n=r['n_gt']
            delta_text=f"{float(r['delta_pp']):+.2f}" if r['delta_pp'] else 'N/A'
            body+=f'<tr><td>{esc(r["slice"])}</td><td>{esc(r["v1_tp"]+"/"+n+" ("+numpct(a1)+")")}</td><td>{esc(r["v2_tp"]+"/"+n+" ("+numpct(b1)+")")}</td><td class="bars">{bars}</td><td>{esc(delta_text)}</td><td>{esc(r["delta_tp"])}</td></tr>'
        body+='</tbody></table></div>'
    body+='<h2>04 / Timeline — miss theo frame</h2><p class="muted">Trục ngang: frame; trục dọc: số hộp nhãn không khớp. Vạch đỏ: gần khoảng đứt; không phải xác nhận lỗi quy trình.</p>'
    for s in dict.fromkeys(r['sequence'] for r in timeline):
        rr=[r for r in timeline if r['sequence']==s]; mx=max(1,max(int(r[v]) for r in rr for v in ['v1_fn','v2_fn'])); n=len(rr); sx=lambda i: 45+i* (720/max(1,n-1)); sy=lambda v: 105-80*int(v)/mx
        gap=''.join(f'<rect x="{sx(i)-5:.1f}" y="20" width="10" height="85" fill="#f7c8c3"/>' for i,r in enumerate(rr) if r['near_gap'].lower()=='true')
        lines=''.join(f'<polyline points="'+ ' '.join(f'{sx(i):.1f},{sy(r[k]):.1f}' for i,r in enumerate(rr)) +f'" stroke="{c}" stroke-width="2" fill="none"/>' for k,c in [('v1_fn','#8c9bac'),('v2_fn','#286b9d')])
        body+=f'<div class="card"><b>{esc(s)}</b><svg viewBox="0 0 790 125" role="img" aria-label="Miss theo frame"><path d="M45 15V105H765" stroke="#9eb0c1" fill="none"/>{gap}{lines}<text x="8" y="25" font-size="12">{mx}</text><text x="20" y="107" font-size="12">0</text><text x="45" y="122" font-size="12">0</text><text x="747" y="122" font-size="12">{n-1}</text></svg></div>'
    body+='<h2>05 / Weighted recall</h2>'+table(['Model','Weighted recall','Ordinary recall','IDSW'],[(v,pair(w['weighted_tp'],w['weighted_n_gt']),pct(summary['metrics'][v]['pooled']['recall']),summary['metrics'][v]['pooled']['idsw']) for v,w in [('v1',wa),('v2',wb)]])
    body+='<h2>06 / Triage và hồ sơ</h2>'+table(['Root cause','Số mã hợp lệ trong tệp nhập'],[(c,checks['triage']['counts'][c]) for c in CAUSES])+'<p class="muted">Không có tệp xác minh thì 0 nghĩa là chưa nhập, không phải không có lỗi. Kiểm định dạng không xác nhận đúng nguyên nhân.</p>'+table(['Hạng mục','Trạng thái'],[(k,checks[k]['status']) for k in ['triage','fixes','submission']])
    (out/'dashboard.html').write_text(page('Triage analytics dashboard',summary['mode'],body),encoding='utf-8')

def make_inspector(out,mode,rows,accepted):
    body='<div class="notice">NỘI BỘ: có số liệu từng track/episode. Không đưa lên AI bên ngoài, không chụp đưa vào slide, không commit. Dùng error_triage.html gốc để xác minh BEV và xuất triage/fixes.</div><nav><a href="dashboard.html">Dashboard</a><a href="episode_inspector_LOCAL_ONLY.json">JSON nội bộ</a></nav><div class="toolbar"><label>Tìm <input id="search" placeholder="Episode / sequence / loại"></label><label>Loại <select id="type"><option value="">Tất cả</option>'+''.join(f'<option>{t}</option>' for t in ['miss','fp','id','cls','yaw','size'])+'</select></label><span id="count"></span></div>'
    for i,e in enumerate(rows,1):
        ep=e['ep']; status=accepted.get(ep,{}); fields=['seq','side','track','cls','f0','f1','n_frames','pts_med','pts_min','dist','near_gap','co_eps','speed','score','iou','lab_size_jump','lab_yaw_jump','v1_same_type_overlap']; label='Đã nhập '+status['root_cause'] if status else 'PENDING'
        body+=f'<details data-type="{esc(e["type"])}" data-search="{esc((ep+" "+e["seq"]+" "+e["type"]).lower())}"><summary>{i:02d} · {esc(ep)} · {esc(label)}</summary>'
        body+=table(['Số đo','Giá trị'],[(k,e.get(k)) for k in fields])+'<h3>Đối chiếu cùng hộp nhãn / frame</h3>'+table(['Frame','Label ID','Điểm nhãn','V1 match','V1 pred ID','V1 IoU','V2 match','V2 pred ID','V2 IoU'],[(r['frame'],r['label_id'],r['label_points'],r['v1']['matched'],r['v1']['pred_id'],r['v1']['iou'],r['v2']['matched'],r['v2']['pred_id'],r['v2']['iou']) for r in e['aligned_label_rows']])
        body+='<h3>Phép kiểm gợi ý — không phải kết luận</h3><ul>'+''.join('<li>'+esc(p)+'</li>' for p in e['prompts'])+'</ul>'
        if status: body+='<p><b>Bằng chứng đã nhập:</b> '+esc(status['evidence'])+'</p>'
        body+='</details>'
    body+='''<script>const s=document.getElementById('search'),t=document.getElementById('type');function filter(){let n=0;document.querySelectorAll('details[data-type]').forEach(el=>{const ok=el.dataset.search.includes(s.value.toLowerCase().trim())&&(!t.value||el.dataset.type===t.value);el.hidden=!ok;if(ok)n++});document.getElementById('count').textContent=n+' episode';}s.oninput=filter;t.onchange=filter;filter();</script>'''
    (out/'inspector_LOCAL_ONLY.html').write_text(page('Episode evidence inspector',mode,body),encoding='utf-8')

def make_report(out,summary,checks,totals,reason,weights,group):
    a,b=[summary['metrics'][v]['pooled'] for v in ('v1','v2')]; wa,wb=[summary['weighted_recall'][v] for v in ('v1','v2')]; delta=(b['recall']-a['recall'])*100 if a['recall'] is not None and b['recall'] is not None else None
    diff='N/A' if delta is None else f'{delta:+.2f} điểm %'
    wd='N/A' if wa['recall'] is None or wb['recall'] is None else f"{(wb['recall']-wa['recall'])*100:+.2f} điểm %"
    t=checks['triage']; f=checks['fixes']; md=f'''# Báo cáo gửi đội mô hình — Nhóm {group} (DRAFT)

> {summary['mode'].upper()} · Bản nháp tự động, chưa được nhóm duyệt. Không nộp bản synthetic.

## Kết luận ngắn (2 câu)

Recall gộp thay đổi {diff}; IDSW {a['idsw']} → {b['idsw']}. Chưa đủ căn cứ để kết luận chất lượng mô hình độc lập với nhãn, cảm biến và quy trình.

## Suy giảm recall và phân loại nguyên nhân

Recall v1 = {pair(a['tp'],a['n_gt'])}, v2 = {pair(b['tp'],b['n_gt'])}. Chênh lệch {diff}. Cùng hộp nhãn/frame: chỉ v1 khớp {totals.get('v1_only',0)}, chỉ v2 khớp {totals.get('v2_only',0)}.

| Nguyên nhân | Số episode trong mẫu v2 đã nhập hợp lệ | Số đã phân loại dùng làm mẫu số |
|---|---:|---:|
'''
    for c in CAUSES: md+=f"| {c} | {t['counts'][c] if t['status']!='PENDING' else 'N/A'} | {t['valid'] if t['status']!='PENDING' else 'N/A'} |\n"
    md+=f'''\nTriage: {t['status']} ({t['valid']}/{t['total']}). Các mã nhập do nhóm chịu trách nhiệm xác minh. Chưa đủ chứng cứ để quy phần chênh lệch recall theo nguyên nhân; mẫu ưu tiên loại lỗi không đại diện ngẫu nhiên cho mọi hộp.

## Căn cứ sửa nhãn

Fixes: {f['status']}; {f['valid']}/{f['rows']} dòng hợp lệ về định dạng. [Nhóm bổ sung lý do, phép đo LiDAR đã kiểm, số chất lượng nhãn coach trả; không đưa số từng box vào báo cáo.]

## Phát hiện

| # | Nguyên nhân gốc | Bằng chứng (số) | Khuyến nghị | Ưu tiên |
|---|---|---|---|---|
| 1 | Chưa xác minh | [số tổng hợp] | [nhóm điền] | [nhóm điền] |
| 2 | Chưa xác minh | [số tổng hợp] | [nhóm điền] | [nhóm điền] |
| 3 | Chưa xác minh | [số tổng hợp] | [nhóm điền] | [nhóm điền] |

## Recall có trọng số theo class

Trọng số class 1–5: {', '.join(f'{x:g}' for x in weights)}. Lý do cần nhóm xác nhận: {reason}.

| Phiên bản | Tổng trọng số hộp nhãn đã khớp | Tổng trọng số mọi hộp nhãn | Recall có trọng số |
|---|---:|---:|---:|
| v1 | {wa['weighted_tp']:g} | {wa['weighted_n_gt']:g} | {pct(wa['recall'])} |
| v2 | {wb['weighted_tp']:g} | {wb['weighted_n_gt']:g} | {pct(wb['recall'])} |

Recall thường: {pct(a['recall'])} → {pct(b['recall'])} ({diff}); weighted recall thay đổi {wd}. IDSW báo riêng: {a['idsw']} → {b['idsw']}.

## Quyết định: [Release / Hold / Rework — nhóm xác nhận điều kiện]

Chi tiết trong decision.md do nhóm hoàn thiện.
'''
    (out/'group_report_DRAFT.md').write_text(md,encoding='utf-8')
    (out/'decision_DRAFT.md').write_text(f'''# Quyết định — Nhóm {group} (DRAFT)\n\n> {summary['mode'].upper()} · Không phải quyết định đã phê duyệt.\n\n| Đối tượng | Quyết định | Lý do | Điều kiện / việc cần làm |\n|---|---|---|---|\n| Mô hình v2 | [Nhóm chọn] | Recall {diff}; IDSW {a['idsw']} → {b['idsw']} | Xác minh nguyên nhân, kiểm bằng chứng |\n| Bộ nhãn | [Nhóm chọn] | Chưa có ground truth sạch | Xác minh LiDAR, ghi căn cứ sửa và phản hồi coach |\n''',encoding='utf-8')

def enhance(pack,out,triage_path,fixes_path,submission_dir,expected,reason,weights):
    summary=read_json(out/'summary.json'); sample=read_json(out/'sample40.json'); ids=sample['sample']
    if len(ids)!=40 or len(set(ids))!=40: raise ValueError('Mẫu không đủ 40 ID duy nhất')
    if submission_dir:
        submission_dir=submission_dir.resolve()
        # Always validate the actual submission copies if checking a submission repo.
        t=submission_dir/'ket-qua/triage.json'; f=submission_dir/'ket-qua/fixes.csv'
        if triage_path and triage_path.resolve()!=t.resolve(): raise ValueError('Khi kiểm repo nộp, triage phải là bản trong repo')
        if fixes_path and fixes_path.resolve()!=f.resolve(): raise ValueError('Khi kiểm repo nộp, fixes phải là bản trong repo')
        triage_path=t if t.is_file() else None; fixes_path=f if f.is_file() else None
    rows,seq_data,totals=build_inspector(pack,ids)
    a,b=[summary['metrics'][v]['pooled'] for v in ('v1','v2')]
    if sum(totals.values())!=a['n_gt'] or totals.get('both',0)+totals.get('v1_only',0)!=a['tp'] or totals.get('both',0)+totals.get('v2_only',0)!=b['tp']: raise ValueError('Paired counts không khớp V1')
    tc,accepted=validate_triage(triage_path,ids); fc=validate_fixes(fixes_path,seq_data); sc=submission_check(submission_dir,sample,tc,fc,expected)
    checks={'mode':summary['mode'],'triage':tc,'fixes':fc,'submission':sc,'note':'Kiểm định dạng, không chấm đúng sai, không tự xác nhận hồ sơ đủ điều kiện nộp.'}
    save_json(out/'validation.json',checks); save_json(out/'paired_counts.json',totals); save_json(out/'episode_inspector_LOCAL_ONLY.json',rows)
    make_dashboard(out,summary,read_csv(out/'slices.csv'),read_csv(out/'timeline.csv'),checks,totals)
    make_inspector(out,summary['mode'],rows,accepted); make_report(out,summary,checks,totals,reason,weights,sample['group_code'])
    before=summary['input_sha256']; after={p:sha256(pack/p) for p in before}
    if before!=after: raise RuntimeError('Dữ liệu thay đổi khi tạo V2')
    return checks
