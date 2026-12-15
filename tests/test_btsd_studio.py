"""Studio guardrail tests (no external services or real data)."""
import json
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_v3 import Studio, FILES

@pytest.fixture
def setup_studio(tmp_path):
    pack=tmp_path/'pack'; pack.mkdir()
    (pack/'model_report.json').write_text(json.dumps({'title':'SYNTHETIC test'}))
    return Studio(tmp_path/'results'), {'mode':'synthetic','data':str(pack),'group':'BTSD-SIM','weights':'1,1,1,2,2','reason':'test'}

def test_invalid_group(setup_studio):
    s,p=setup_studio
    with pytest.raises(ValueError,match='mã nhóm'): s.start({**p,'group':'bad group'})

def test_real_confirmation_and_synthetic_guard(setup_studio):
    s,p=setup_studio
    with pytest.raises(ValueError,match='xác nhận'): s.start({**p,'mode':'real'})
    with pytest.raises(ValueError,match='synthetic'): s.start({**p,'mode':'real','confirmed':True})

def test_invalid_weights_and_missing_path(setup_studio):
    s,p=setup_studio
    with pytest.raises(ValueError,match='trọng số'): s.start({**p,'weights':'1,1,0,1,1'})
    with pytest.raises(ValueError,match='student_pack'): s.start({**p,'data':p['data']+'/missing'})

def test_history_id_and_allowlist(setup_studio):
    s,p=setup_studio
    with pytest.raises(ValueError,match='Run ID'): s.load('../student_pack')
    assert not s.history()
    assert 'metrics_repro.md' in FILES and 'labels.csv' not in FILES
