import csv,json
from pathlib import Path
import numpy as np
from src.btsd.review import validate_triage,validate_fixes,submission_check,make_inspector,read_json


def tri(tmp_path,rows):
    p=tmp_path/'triage.json';p.write_text(json.dumps(rows));return p

def item(ep='a',cause='MDL',evidence='10 điểm'):
    return dict(ep=ep,root_cause=cause,evidence=evidence)

def fx(tmp_path,rows):
    p=tmp_path/'fixes.csv'
    with p.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['op','seq','track','a1','a2','a3','a4']);w.writerows(rows)
    return p

def seqs(): return {'sequence_01':{'n_frames':60,'labels':{'frame':np.array([0,1,2,3,4,5,6]),'id':np.array([1,1,1,1,2,2,2])}}}
def row(op,track,a='',b='',c='',d=''): return [op,'sequence_01',track,a,b,c,d]

def test_triage_pending():
    c,a=validate_triage(None,['a']);assert c['status']=='PENDING' and not a

def test_triage_complete(tmp_path):
    c,a=validate_triage(tri(tmp_path,[item('a'),item('b','SNS')]),['a','b']);assert c['status']=='COMPLETE_FORMAT' and c['counts']['SNS']==1

def test_triage_rejects_duplicate_outside_and_no_number(tmp_path):
    c,a=validate_triage(tri(tmp_path,[item('a'),item('a'),item('c'),item('b',evidence='no number')]),['a','b']);assert c['status']=='INVALID' and c['valid']==0 and len(c['errors'])==3

def test_triage_partial(tmp_path):
    c,a=validate_triage(tri(tmp_path,[item()]),['a','b']);assert c['status']=='PARTIAL' and c['valid']==1

def test_fixes_sequence_split_merge(tmp_path):
    p=fx(tmp_path,[row('split',1,2),row('merge',30001,2),row('set_yaw',30001,6,0.5),row('set_class',1,3)])
    c=validate_fixes(p,seqs());assert c['status']=='COMPLETE_FORMAT' and c['valid']==4

def test_fixes_deleted_track_and_bad_params(tmp_path):
    p=fx(tmp_path,[row('delete_label',1,0,3),row('set_size',1,4,2,2),row('set_yaw',2,4,7),row('set_class',2,6)])
    c=validate_fixes(p,seqs());assert c['status']=='INVALID' and c['valid']==1

def test_fixes_limit(tmp_path):
    c=validate_fixes(fx(tmp_path,[row('set_class',1,2)]*31),seqs());assert c['valid']==30 and c['status']=='INVALID'

def test_empty_fixes_valid(tmp_path):
    c=validate_fixes(fx(tmp_path,[]),seqs());assert c['status']=='COMPLETE_FORMAT' and c['rows']==0

def test_submission_not_ready(tmp_path):
    c=submission_check(tmp_path,{}, {'status':'PENDING'},{'status':'PENDING'},4);assert c['status']=='INCOMPLETE' and c['individual_reports']==0

def test_inspector_escapes_user_text(tmp_path):
    e={'ep':'a','type':'id','seq':'s','aligned_label_rows':[],'prompts':['<script>evil</script>']}
    make_inspector(tmp_path,'synthetic',[e],{'a':item('a',evidence='<img src=x onerror=evil> 1')})
    text=(tmp_path/'inspector_LOCAL_ONLY.html').read_text();assert '&lt;img' in text and '<img src=x' not in text and '&lt;script&gt;evil' in text
