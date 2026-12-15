from dataclasses import dataclass
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

@dataclass
class FactorFit:
    fit_id: str
    target: str
    cutoff: str
    group: str
    columns: list
    mean: np.ndarray
    std: np.ndarray
    weights: np.ndarray
    variance: np.ndarray
    ratio: np.ndarray
    n_fit: int
    missing: np.ndarray

    def project(self, frame):
        z=(frame[self.columns].to_numpy(dtype=float)-self.mean)/self.std
        return np.nan_to_num(z,nan=0) @ self.weights.T

def fit_factors(X,columns,groups,target,cutoff,panel_start):
    train=X.loc[panel_start:cutoff,sorted(columns)]
    result={}
    for group in ['global']+[str(g) for g in range(1,9)]:
        cols=list(train.columns) if group=='global' else [s for s in train if groups[s]==int(group)]
        values=train[cols].to_numpy(float)
        mean=np.nanmean(values,axis=0); std=np.nanstd(values,axis=0,ddof=0)
        if len(cols)<2 or not (np.isfinite(std)&(std>0)&np.isfinite(mean)).all():
            raise ValueError(f'{target}/{cutoff}/{group}: invalid fixed predictor variance')
        z=np.nan_to_num((values-mean)/std,nan=0)
        k=3 if group=='global' else 1
        with threadpool_limits(limits=1):
            _,singular,vt=np.linalg.svd(z,full_matrices=False)
        weights=vt[:k].copy()
        for row in weights:
            # Sorted column IDs provide lexicographic tie breaking.
            if row[np.argmax(np.abs(row))]<0: row*=-1
        var=singular**2/(len(z)-1)
        result[group]=FactorFit(f'{target}_{cutoff}_{group}',target,str(cutoff),group,cols,mean,std,weights,var[:k],var[:k]/var.sum(),len(z),np.isnan(values).sum(axis=0))
    return result
