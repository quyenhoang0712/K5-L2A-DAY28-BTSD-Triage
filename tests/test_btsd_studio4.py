"""V4 additions: read-only attachment, frame access and local report bundles."""
import hashlib, json, zipfile, io, base64, struct
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_v4 import Studio

@pytest.fixture
def studio(tmp_path):
    s=Studio(tmp_path/'results'); pack=tmp_path/'pack'; seq=pack/'sequence_01'; seq.mkdir(parents=True)
    b64=base64.b64encode(struct.pack('<hh',100,-100)).decode()
    (seq/'bev_points.js').write_text('window.D28_PTS["sequence_01"] = '+json.dumps({'scale_m':.01,'frames':[b64]*60})+';')
    for name,idkey in [('labels.csv','track_id'),('predictions.csv','pred_id'),('predictions_v1.csv','pred_id')]:
        (seq/name).write_text(f'frame,timestamp,{idkey},x,y,z,l,w,h,yaw,cls,score\n0,0,10,1,-1,0,4,2,1,0,1,0.9\n')
    out=tmp_path/'out';out.mkdir(); (out/'metrics_repro.md').write_text('# Synthetic')
    manifest={str(p.relative_to(pack)):hashlib.sha256(p.read_bytes()).hexdigest() for p in pack.rglob('*') if p.is_file()}
    s.result={'summary':{'input_sha256':manifest,'mode':'synthetic'},'path':str(out),'files':['metrics_repro.md']};s.state={'status':'done'}
    return s,pack

def test_attach_frame(studio):
    s,pack=studio
    with pytest.raises(ValueError,match='Gắn'): s.frame('sequence_01',0)
    s.attach(str(pack));d=s.frame('sequence_01',0)
    assert d['labels'][0]['id']==10 and d['v1'][0]['l']==4 and d['v2'][0]['cls']==1
    assert struct.unpack('<hh',base64.b64decode(d['points']))==(100,-100)
    assert not s.frame('sequence_01',1)['labels']

def test_changed_pack(studio):
    s,p=studio;s.attach(str(p)); (p/'sequence_01/labels.csv').write_text('changed')
    with pytest.raises(ValueError,match='thay đổi'): s.frame('sequence_01',0)
    with pytest.raises(ValueError,match='SHA-256'): s.attach(str(p))

def test_invalid_frame(studio):
    s,p=studio;s.attach(str(p))
    for seq,f in [('../foo',0),('sequence_01',60),('sequence_06',0)]:
        with pytest.raises(ValueError):s.frame(seq,f)

def test_bundle(studio):
    s,_=studio
    with zipfile.ZipFile(io.BytesIO(s.bundle('T2'))) as z:
        assert set(z.namelist())=={'LOCAL_ONLY.txt','metrics_repro.md'}
        assert b'synthetic' in z.read('LOCAL_ONLY.txt')
    with pytest.raises(ValueError):s.bundle('../')

def test_assets():
    root=Path(__file__).resolve().parents[1]/'src/btsd/studio4'
    assert all((root/f).is_file() for f in ('index.html','style.css','app.js'))
