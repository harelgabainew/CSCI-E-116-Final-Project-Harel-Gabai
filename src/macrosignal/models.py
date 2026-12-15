import numpy as np

def ols(x,y,origin):
    design=np.column_stack([np.ones(len(x)),x])
    beta,_,rank,s=np.linalg.lstsq(design,y,rcond=None)
    condition=float(s[0]/s[-1]) if s[-1]>0 else float('inf')
    if rank!=design.shape[1] or len(y)<=rank or not np.isfinite(beta).all():
        raise ValueError(f'invalid OLS rank={rank}, columns={design.shape[1]}, n={len(y)}')
    prediction=float(np.r_[1,origin]@beta)
    if not np.isfinite(prediction): raise ValueError('nonfinite forecast')
    return prediction,dict(rank=int(rank),n_parameters=design.shape[1],condition_number=condition)
