#!/usr/bin/env python3
"""BTSD Triage Studio. Local loopback only; no upload or external dependencies."""
import argparse, csv, json, math, os, re, secrets, subprocess, sys, threading, webbrowser, hashlib, io, zipfile
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

ROOT=Path(__file__).resolve().parent
ASSETS=ROOT/'src/btsd/studio4'
FILES=('metrics_repro.md','slices.md','weighted_recall.md','group_report_DRAFT.md','decision_DRAFT.md','metrics.csv','slices.csv','weighted_recall.csv','timeline.csv','report_comparison.csv','paired_counts.json','summary.json','validation.json','sample40.json','evidence_LOCAL_ONLY.csv','episode_inspector_LOCAL_ONLY.json','inspector_LOCAL_ONLY.html','dashboard.html')

def read_json(p):
    return json.loads(p.read_text(encoding='utf-8'))

def collect(out):
    data={k:read_json(out/n) for k,n in {'summary':'summary.json','validation':'validation.json','paired':'paired_counts.json','episodes':'episode_inspector_LOCAL_ONLY.json','sample':'sample40.json'}.items()}
    for name in ('slices','timeline','weighted_recall'):
        with (out/(name+'.csv')).open(encoding='utf-8',newline='') as f: data[name]=list(csv.DictReader(f))
    data['files']=[n for n in FILES if (out/n).is_file()]
    data['path']=str(out)
    return data

class Studio:
    def __init__(self,base):
        self.base=base.resolve(); self.lock=threading.Lock(); self.token=secrets.token_urlsafe(32)
        self.state={'status':'idle','message':'Chọn dữ liệu để bắt đầu.','path':None}; self.result=None; self.pack=None
    def start(self,p):
        if not isinstance(p,dict): raise ValueError('Yêu cầu không hợp lệ.')
        mode=p.get('mode'); group=p.get('group','').strip()
        if mode not in ('synthetic','real') or not re.fullmatch(r'[A-Za-z0-9_-]{2,24}',group): raise ValueError('Chọn mode và mã nhóm hợp lệ (2–24 ký tự).')
        if mode=='real' and not p.get('confirmed'): raise ValueError('Cần xác nhận quyền sử dụng dữ liệu và mã nhóm.')
        pack=Path(p.get('data','')).expanduser().resolve()
        if not pack.is_dir() or not (pack/'model_report.json').is_file(): raise ValueError('Chọn thư mục student_pack có model_report.json, không chọn ZIP.')
        # Prevent accidental use of our distributed simulation as a real submission.
        marker=(pack.parent/'synthetic_scenarios.json').exists()
        report=read_json(pack/'model_report.json')
        if mode=='real' and (marker or 'synthetic' in str(report.get('title','')).lower()): raise ValueError('Phát hiện gói synthetic; không chạy dưới chế độ real.')
        weights=[float(x) for x in p.get('weights','1,1,1,2,2').split(',')]
        if len(weights)!=5 or not all(math.isfinite(w) and w>0 for w in weights): raise ValueError('Cần 5 trọng số dương hữu hạn.')
        reason=p.get('reason','').strip()
        if not reason: raise ValueError('Nhập lý do trọng số (có thể ghi chưa xác nhận).')
        out=self.base/mode/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        if ROOT==out or ROOT in out.parents or pack==out or pack in out.parents or out in pack.parents: raise ValueError('Output phải nằm ngoài repo và gói dữ liệu.')
        cmd=[sys.executable,str(ROOT/'run_v2.py'),'--mode',mode,'--data',str(pack),'--group',group,'--out',str(out),'--weights',','.join(map(str,weights)),'--weight-reason',reason]
        for k in ('triage','fixes'):
            if p.get(k):
                path=Path(p[k]).expanduser().resolve()
                if not path.is_file() or path.suffix.lower()!=('.json' if k=='triage' else '.csv'): raise ValueError(f'Tệp {k} không hợp lệ.')
                cmd.extend(['--'+k,str(path)])
        if p.get('submission'):
            if p.get('triage') or p.get('fixes'): raise ValueError('Chọn repo nộp hoặc tệp triage/fixes riêng, không chọn cả hai.')
            path=Path(p['submission']).expanduser().resolve()
            if not path.is_dir(): raise ValueError('Thư mục repo nộp không tồn tại.')
            members=int(p.get('members',4))
            if members not in (4,5): raise ValueError('Nhóm phải có 4 hoặc 5 thành viên.')
            cmd+=['--submission-dir',str(path),'--expected-members',str(members)]
        with self.lock:
            if self.state['status']=='running': raise ValueError('Đang có một lượt phân tích.')
            self.state={'status':'running','message':'Đang chạy evalkit V2…','path':None}; self.result=None; self.pack=None
        def work():
            try:
                proc=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=1800)
                if proc.returncode: raise RuntimeError((proc.stderr or proc.stdout)[-4000:])
                result=collect(out)
                with self.lock:
                    self.result=result; self.pack=pack; self.state={'status':'done','message':'Đã hoàn thành phân tích.','path':str(out),'log':proc.stdout[-4000:]}
            except Exception as e:
                with self.lock: self.state={'status':'error','message':str(e),'path':None}
        threading.Thread(target=work,daemon=True).start()
    def history(self):
        return [{'id':f'{m}/{p.name}','mode':m,'name':p.name} for m in ('synthetic','real') for p in sorted((self.base/m).glob('*'),reverse=True) if p.is_dir() and (p/'episode_inspector_LOCAL_ONLY.json').is_file() and (p/'validation.json').is_file()][:100]
    def load(self,ident):
        if not re.fullmatch(r'(synthetic|real)/\d{8}-\d{6}-\d{6}',ident): raise ValueError('Run ID không hợp lệ.')
        path=(self.base/ident).resolve()
        if self.base not in path.parents: raise ValueError('Run ngoài thư mục kết quả.')
        with self.lock:
            if self.state['status']=='running': raise ValueError('Đang phân tích.')
            self.result=collect(path); self.pack=None; self.state={'status':'done','message':'Đã mở lượt phân tích cũ.','path':str(path)}

    def attach(self, raw):
        with self.lock:
            if self.state['status']!='done' or not self.result: raise ValueError('Cần mở kết quả trước.')
            pack=Path(raw).expanduser().resolve()
            manifest=self.result['summary']['input_sha256']
            if not manifest: raise ValueError('Thiếu manifest đầu vào.')
            for name,digest in manifest.items():
                p=(pack/name).resolve()
                if pack not in p.parents or not p.is_file(): raise ValueError('Gói không khớp lượt chạy (thiếu tệp).')
                if hashlib.sha256(p.read_bytes()).hexdigest()!=digest: raise ValueError('Gói không khớp SHA-256; chạy phân tích mới nếu dữ liệu đã đổi.')
            self.pack=pack
        return {'attached':True}
    def frame(self, seq, f):
        with self.lock:
            if not self.pack or not self.result: raise ValueError('Gắn đúng student_pack để xem BEV.')
            if not re.fullmatch(r'sequence_0[1-5]',seq) or not 0<=f<60: raise ValueError('Sequence/frame không hợp lệ.')
            pack=self.pack; manifest=self.result['summary']['input_sha256']
            def verified(name):
                rel=f'{seq}/{name}'; p=(pack/rel).resolve()
                if pack not in p.parents or rel not in manifest: raise ValueError('Tệp không thuộc manifest.')
                raw=p.read_bytes()
                if hashlib.sha256(raw).hexdigest()!=manifest[rel]: raise ValueError('Dữ liệu đã thay đổi; cần chạy lại.')
                return raw.decode('utf-8')
            def boxes(name,idkey):
                return [dict(id=int(r[idkey]),cls=int(float(r['cls'])),**{k:float(r[k]) for k in ('x','y','z','l','w','h','yaw')}) for r in csv.DictReader(io.StringIO(verified(name))) if int(r['frame'])==f]
            text=verified('bev_points.js'); prefix=f'window.D28_PTS["{seq}"] = '
            _,mark,raw=text.partition(prefix)
            if not mark or not raw.rstrip().endswith(';'): raise ValueError('BEV không đúng schema.')
            pts=json.loads(raw.rstrip()[:-1]); return {'seq':seq,'frame':f,'points':pts['frames'][f],'scale':pts.get('scale_m',.1),'labels':boxes('labels.csv','track_id'),'v1':boxes('predictions_v1.csv','pred_id'),'v2':boxes('predictions.csv','pred_id')}
    def bundle(self, stage):
        with self.lock:
            if not self.result: raise ValueError('Chưa có kết quả.')
            names={'T2':['metrics_repro.md','metrics.csv','report_comparison.csv'],'T3':['slices.md','slices.csv','timeline.csv'],'T6':['weighted_recall.md','weighted_recall.csv','group_report_DRAFT.md','decision_DRAFT.md'],'all':['metrics_repro.md','metrics.csv','report_comparison.csv','slices.md','slices.csv','timeline.csv','weighted_recall.md','weighted_recall.csv','group_report_DRAFT.md','decision_DRAFT.md']}
            if stage not in names: raise ValueError('Chặng không hợp lệ.')
            # Timeline and sequence-level statistics stay local, like the existing individual downloads.
            out=Path(self.result['path']); buf=io.BytesIO()
            with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
                z.writestr('LOCAL_ONLY.txt',f"Mode: {self.result['summary']['mode']}\nChỉ dùng nội bộ theo quy định lớp. DRAFT cần nhóm duyệt. Không phải hồ sơ đã nộp.\n")
                for name in names[stage]:
                    if name in self.result['files']: z.writestr(name,(out/name).read_bytes())
            return buf.getvalue()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send_data(self,data,kind='application/json; charset=utf-8',status=200,attachment=None):
        if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False,allow_nan=False).encode() if kind.startswith('application/json') else data.encode()
        self.send_response(status); self.send_header('Content-Type',kind); self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        if attachment: self.send_header('Content-Disposition',f'attachment; filename="{attachment}"')
        self.end_headers(); self.wfile.write(data)
    def trusted(self):
        return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
    def authorized(self):
        return self.trusted() and secrets.compare_digest(self.headers.get('X-Studio-Token',''),self.server.studio.token)
    def do_HEAD(self):
        self.send_response(200 if self.trusted() and self.path=='/' else 404); self.end_headers()
    def do_GET(self):
        if not self.trusted(): return self.send_data({'error':'Forbidden'},status=403)
        s=self.server.studio; path=urlsplit(self.path).path
        try:
            if path=='/': return self.send_data((ASSETS/'index.html').read_text().replace('__TOKEN__',s.token),'text/html; charset=utf-8')
            if path in ('/app.js','/style.css'): return self.send_data((ASSETS/path[1:]).read_bytes(), 'text/javascript; charset=utf-8' if path.endswith('.js') else 'text/css; charset=utf-8')
            if not self.authorized(): return self.send_data({'error':'Forbidden'},status=403)
            if path=='/api/status': return self.send_data(s.state)
            if path=='/api/history': return self.send_data(s.history())
            if path=='/api/result': return self.send_data({**(s.result or {}),'pack_attached':s.pack is not None})
            if path=='/api/frame':
                q=parse_qs(urlsplit(self.path).query); return self.send_data(s.frame(q['seq'][0],int(q['frame'][0])))
            if path=='/api/bundle':
                stage=parse_qs(urlsplit(self.path).query).get('stage',[''])[0]; return self.send_data(s.bundle(stage),'application/zip',attachment=f'BTSD_{stage}_LOCAL_ONLY.zip')
            if path=='/api/defaults': return self.send_data({'synthetic':str(Path.home()/'Desktop/Day28-Simulation/student_pack'),'real':str(ROOT/'student_pack'),'repo':str(ROOT)})
            if path=='/api/file':
                name=parse_qs(urlsplit(self.path).query).get('name',[''])[0]
                if not s.result or name not in s.result['files']: raise ValueError('Tệp không có trong kết quả hiện tại.')
                p=(Path(s.result['path'])/name).resolve()
                if p.parent!=Path(s.result['path']).resolve(): raise ValueError('Đường dẫn không hợp lệ.')
                return self.send_data(p.read_bytes(),'application/octet-stream',attachment=name)
            return self.send_data({'error':'Not found'},status=404)
        except (ValueError,OSError,TypeError,KeyError) as e: return self.send_data({'error':str(e)},status=400)
    def do_POST(self):
        if not self.authorized() or self.headers.get('Origin')!=f'http://127.0.0.1:{self.server.server_port}': return self.send_data({'error':'Forbidden'},status=403)
        s=self.server.studio
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=65536: raise ValueError('Yêu cầu quá lớn hoặc rỗng.')
            p=json.loads(self.rfile.read(n)); path=urlsplit(self.path).path
            if path=='/api/run': s.start(p); return self.send_data({'ok':True})
            if path=='/api/load': s.load(p['id']); return self.send_data({'ok':True})
            if path=='/api/attach': return self.send_data(s.attach(p['data']))
            if path=='/api/pick':
                if sys.platform!='darwin': raise ValueError('Máy này không hỗ trợ Finder picker; nhập đường dẫn trực tiếp.')
                script='POSIX path of (choose folder with prompt "Chọn thư mục local")' if p.get('kind')=='folder' else 'POSIX path of (choose file with prompt "Chọn tệp local")'
                r=subprocess.run(['osascript','-e',script],capture_output=True,text=True,timeout=180)
                return self.send_data({'path':r.stdout.strip() if r.returncode==0 else ''})
            return self.send_data({'error':'Not found'},status=404)
        except (ValueError,OSError,KeyError,TypeError,AttributeError,subprocess.SubprocessError) as e: return self.send_data({'error':str(e)},status=400)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--port',type=int,default=8765); p.add_argument('--no-open',action='store_true'); p.add_argument('--results',type=Path,default=ROOT.parent/'Day28_BTSD_results'); a=p.parse_args()
    if not (ROOT/'run_v2.py').is_file(): p.error('Cần cài Pipeline V1 và V2 trước.')
    server=ThreadingHTTPServer(('127.0.0.1',a.port),Handler); server.studio=Studio(a.results)
    url=f'http://127.0.0.1:{server.server_port}'; print('BTSD Triage Studio V4:',url,flush=True)
    if not a.no_open: threading.Timer(.4,lambda:webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: print('\nĐã dừng Studio.')
    finally: server.server_close()
if __name__=='__main__': main()
