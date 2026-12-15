import numpy as np
import pandas as pd
from macrosignal.evaluate import intervals,metrics

def test_intervals_use_matured_errors_only():
    pool=pd.DataFrame(dict(target=['UNRATE']*4,horizon=[12]*4,model_id=['ar']*4,origin=['2000-01','2000-02','2001-02','2001-03'],endpoint=['2001-01','2001-02','2002-02','2002-03'],error=[1,3,999,999],status=['ok']*4))
    f=pd.DataFrame(dict(target=['UNRATE'],horizon=[12],model_id=['ar'],origin=['2001-02'],yhat=[10.],status=['ok']))
    result=intervals(f,pool,min_n=2)
    assert result.calibration_n.iloc[0]==2
    np.testing.assert_allclose(result[['interval_low','interval_high']].iloc[0],[11.2,12.8])
    assert intervals(f,pool,min_n=60).interval_low.isna().all()
