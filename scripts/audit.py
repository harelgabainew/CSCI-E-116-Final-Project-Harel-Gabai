import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from macrosignal.common import ROOT, write_json
from macrosignal.data import read_source
panel,catalog,audit=read_source()
out=ROOT/'data/processed'; out.mkdir(parents=True,exist_ok=True)
figs=ROOT/'report/figures'; figs.mkdir(parents=True,exist_ok=True)
panel.to_csv(out/'raw_panel.csv')
catalog.to_csv(out/'series_catalog.csv',index=False)
write_json(out/'raw_audit.json',audit)
order=catalog.sort_values(['group','series_id']).series_id.tolist()
fig,axes=plt.subplots(2,1,figsize=(12,7),gridspec_kw={'height_ratios':[3,1]},constrained_layout=True)
axes[0].imshow(panel[order].isna().to_numpy().T,aspect='auto',cmap='Greys',interpolation='nearest')
ticks=list(range(0,len(panel),120)); axes[0].set_xticks(ticks,[str(panel.index[i]) for i in ticks]); axes[0].set_ylabel('Series in official group order'); axes[0].set_title('Observed panel coverage | black = missing')
recent=panel.tail(24).isna().groupby(catalog.set_index('series_id').group,axis=1).mean() if False else panel.tail(24).isna().T.groupby(catalog.set_index('series_id').group).mean().T
axes[1].imshow(recent.T,aspect='auto',vmin=0,vmax=1,cmap='Greys'); axes[1].set_yticks(range(8),range(1,9)); axes[1].set_xticks(range(0,24,3),recent.index.astype(str)[::3],rotation=30); axes[1].set_ylabel('Domain'); axes[1].set_title('Recent edge | fraction missing by group')
fig.savefig(figs/'missingness.png',dpi=170); plt.close(fig)
fig,axes=plt.subplots(3,1,figsize=(12,7),constrained_layout=True)
for ax,t in zip(axes,['INDPRO','CPIAUCSL','UNRATE']):
    ax.plot(panel.index.to_timestamp(),panel[t],color='#087e8b',lw=1.3); ax.set_title(t+' | '+audit['targets'][t]['level_unit']); ax.grid(alpha=.2)
fig.savefig(figs/'raw_targets.png',dpi=170); plt.close(fig)
print(audit)
print(catalog.loc[catalog.series_id!=catalog.metadata_id,['series_id','metadata_id','reason']].to_string(index=False))
