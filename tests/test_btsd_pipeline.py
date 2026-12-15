import numpy as np
import pytest
from src.btsd.pipeline import ratio, metrics, slice_masks, compare_report


def test_zero_denominator():
    assert ratio(0, 0) is None
    assert ratio(0, 8) == 0


def test_metric_counts():
    x=metrics(dict(tp=8,n_gt=10,n_pred=12,fn=2,fp=4,idsw=3,frag=2))
    assert x['recall']==.8
    assert x['precision']==pytest.approx(2/3)


def test_slice_partition_and_boundaries():
    seq={'n_frames':60,'gaps':[30], 'labels': {'frame':np.array([0,20,28,31,40]),'id':np.arange(5),'cls':np.arange(1,6),'box':np.array([[x,0,0,1,1,1,0] for x in [0,10,20,40,50]])},'support':{('label',0,0):(7,0),('label',20,1):(8,10),('label',28,2):(20,20),('label',31,3):(40,40)}}
    m=slice_masks(seq)
    for masks in m.values(): assert np.all(np.sum(list(masks.values()),axis=0)==1)
    assert m['distance_m']['0–<10'].sum()==1
    assert m['gap']['near'].tolist()==[False,False,True,True,False]
    assert m['lidar_points']['missing'].sum()==1
    assert m['position']['middle'].sum()==3


def test_compare_report_count_mismatch():
    actual={v:{'pooled':{'tp':8,'recall':.8}} for v in ['v1','v2']}
    report={'versions':{v:{'pooled':{'tp':7,'recall':.8004}} for v in actual}}
    r=compare_report(actual,report)
    assert [x['match'] for x in r]==[False,True,False,True]
