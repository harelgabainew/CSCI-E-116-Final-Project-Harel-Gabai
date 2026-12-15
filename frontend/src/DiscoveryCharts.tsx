import type {Comparison} from './Experience';
import {formatSkill} from './interpretation';

export function DiscoveryChart({kind,rows}:{kind:string;rows:Comparison[]}){
 const find=(model:string,target:string,horizon:number,metric='rmse',benchmark='ar',period='all')=>rows.find(r=>r.model_id===model&&r.target===target&&r.horizon===horizon&&r.metric===metric&&r.benchmark===benchmark&&r.period===period)!;
 if(kind==='benchmark'){
  const counts=['ar','both'].map(b=>rows.filter(r=>r.period==='all'&&r.metric==='rmse'&&r.benchmark===b&&r.model_id.startsWith('domain_')&&r.model_loss<r.benchmark_loss-1e-10).length);
  return <svg viewBox="0 0 340 115" role="img" aria-label={`${counts[0]} of 96 RMSE comparisons beat AR; ${counts[1]} beat both baselines`}><title>Same 96 domain–target–horizon comparisons; full test RMSE</title>{counts.map((n,i)=><g key={i}><text x="0" y={30+i*52} className="mini-label">{i?'Both':'AR'}</text><rect x="58" y={10+i*52} width={225*n/96} height="30" rx="3" fill={i?'#126b87':'#829da5'}/><text x={68+225*n/96} y={31+i*52} className="mini-value">{n}/96</text></g>)}</svg>;
 }
 const values=kind==='metric'?['mae','rmse'].map(m=>find('domain_2','UNRATE',12,m,'zero').skill_pct):kind==='horizon'?[1,3,6,12].map(h=>find('domain_8','CPIAUCSL',h).skill_pct):['2007-2009','2010-2019','2020-2021','2022-onward'].map(p=>find('global3','UNRATE',12,'rmse','ar',p).skill_pct);
 const labels=kind==='metric'?['MAE','RMSE']:kind==='horizon'?['1m','3m','6m','12m']:['2007–09','2010–19','2020–21','2022–25'];
 const title=kind==='metric'?'Labor factors, unemployment, 12 months: skill against zero change':kind==='horizon'?'Stock factors, CPI: AR-relative RMSE skill by horizon':'Global3, unemployment, 12 months: AR-relative RMSE skill by origin period';
 const bound=Math.max(...values.map(Math.abs))*1.2,zero=51,scale=37/bound;
 const x=(i:number)=>35+i*(270/(values.length-1));
 return <svg viewBox="0 0 340 125" role="img" aria-label={`${title}. ${labels.map((l,i)=>`${l} ${formatSkill(values[i])}%`).join('; ')}`}><title>{title}</title><line x1="15" x2="325" y1={zero} y2={zero} stroke="#bccbcd"/>{kind==='horizon'&&<polyline fill="none" stroke="#126b87" strokeWidth="2.5" points={values.map((v,i)=>`${x(i)},${zero-v*scale}`).join(' ')}/>} {values.map((v,i)=><g key={labels[i]}><title>{labels[i]}: {formatSkill(v)}%</title>{kind==='horizon'?<circle cx={x(i)} cy={zero-v*scale} r="4" fill="#126b87"/>:<rect x={x(i)-15} y={v>=0?zero-v*scale:zero} width="30" height={Math.max(.8,Math.abs(v)*scale)} rx="2" fill={v>=0?'#126b87':'#ad4b22'}/>}<text x={x(i)} y={v>=0?zero-v*scale-8:zero-v*scale+17} textAnchor="middle" className="mini-value">{formatSkill(v)}%</text><text x={x(i)} y="119" textAnchor="middle" className="mini-label">{labels[i]}</text></g>)}</svg>;
}
