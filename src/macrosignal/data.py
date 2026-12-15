"""Strict ingestion of the pinned monthly panel and official metadata."""
import csv
import json
import numpy as np
import pandas as pd
from .common import ROOT, sha, TARGETS

def read_source():
    raw=ROOT/'data/raw'
    manifest=json.loads((raw/'source_manifest.json').read_text())
    for f in manifest['files']:
        assert sha(raw/f['file'])==f['sha256'], 'Pinned source hash mismatch'
    path=raw/f"fred_md_{manifest['vintage']}.csv"
    with path.open(newline='') as f:
        header=next(csv.reader(f))
    assert len(set(header))==len(header), 'Duplicate CSV identifiers'
    table=pd.read_csv(path,dtype=str)
    assert table.iloc[0,0]=='Transform:'
    codes=table.iloc[0,1:].astype(int)
    assert codes.isin(range(1,8)).all()
    dates=pd.to_datetime(table.iloc[1:,0],format='%m/%d/%Y').dt.to_period('M')
    assert not dates.duplicated().any(), 'Duplicate observation month'
    values=table.iloc[1:,1:]
    numeric=values.apply(pd.to_numeric,errors='coerce')
    invalid=(values.notna() & numeric.isna()).sum()
    assert not invalid.any(), f'Invalid numeric strings: {invalid[invalid>0].to_dict()}'
    numeric.index=pd.PeriodIndex(dates,name='month')
    months=pd.period_range(numeric.index.min(),numeric.index.max(),freq='M',name='month')
    missing=months.difference(numeric.index).astype(str).tolist()
    panel=numeric.sort_index().reindex(months).astype(float)
    assert not np.isinf(panel.to_numpy()).any()
    meta=pd.read_csv(raw/'FRED-MD_updated_appendix.csv',encoding='cp1252').rename(columns={'fred':'series_id','tcode':'metadata_tcode'})
    # The appendix's IPB51222s differs only in letter case from the CSV.
    meta['normalized']=meta.series_id.str.upper()
    assert not meta.normalized.duplicated().any()
    meta=meta.set_index('normalized')
    rows=[]
    for sid in panel:
        if sid.upper() not in meta.index:
            rows.append(dict(series_id=sid,group=None,description='',tcode=int(codes[sid]),metadata_tcode=None,inclusion=False,reason='unmatched official metadata'))
            continue
        m=meta.loc[sid.upper()]
        valid=int(codes[sid])==m.metadata_tcode and m.group in range(1,9)
        rows.append(dict(series_id=sid,group=int(m.group),description=m.description,tcode=int(codes[sid]),metadata_tcode=int(m.metadata_tcode),inclusion=valid,reason='verified' if valid else 'code/group conflict',metadata_id=m.series_id,first=str(panel[sid].first_valid_index()),last=str(panel[sid].last_valid_index()),missing_fraction=float(panel[sid].isna().mean())))
    catalog=pd.DataFrame(rows)
    assert set(TARGETS)<=set(panel)
    audit=dict(n_months=len(panel),n_series=len(panel.columns),start=str(panel.index[0]),end=str(panel.index[-1]),duplicate_months=0,missing_months=missing,invalid_numeric_strings=int(invalid.sum()),nonfinite=int(panel.isna().sum().sum()),unmatched=catalog.loc[~catalog.inclusion,'series_id'].tolist(),group_counts=catalog.groupby('group').size().to_dict(),targets={t:dict(TARGETS[t],first=str(panel[t].first_valid_index()),last=str(panel[t].last_valid_index()),missing=int(panel[t].isna().sum()),metadata=catalog.set_index('series_id').loc[t,'description']) for t in TARGETS})
    return panel,catalog,audit
