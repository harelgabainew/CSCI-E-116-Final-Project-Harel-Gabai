import {useEffect,useMemo,useState} from 'react';
import {Activity,ArrowDownToLine,ChevronLeft,ChevronRight,Compass,FlaskConical,Layers3,RotateCcw,History,Eye,EyeOff,Info} from 'lucide-react';
import {ResponsiveContainer,LineChart,Line,XAxis,YAxis,CartesianGrid,Tooltip,ReferenceLine,ReferenceDot,BarChart,Bar,Cell} from 'recharts';
import {Atlas,Discoveries,Network,ComparisonControls,RollingPerformance,ReplayGuide,decodePhase} from './Experience';
import type {PhaseData,State,Loss,Benchmark} from './Experience';
import type {Data,Target,Forecast,Factor} from './types';
import './refinement.css';
import {CoverageNote,MethodNotes,StudyIntro,useStudyCounts} from './Study';
import {IndicatorChoice} from './IndicatorChoice';
import {guide,periodLabel} from './EconomyIntro';

const horizons=[1,3,6,12];
const names:Record<string,string>={ar:'Target history (AR)',global3:'Global PCA · 3 factors',global1:'Global PCA · 1 factor',joint8:'Joint domains · 8 factors',zero:'Zero change'};
const tabs=[['discoveries','Research discoveries',Activity],['network','Signal network',Compass],['atlas','Predictive atlas',Compass],['lab','Forecast lab',FlaskConical],['inspector','Factor inspector',Layers3],['replay','Historical replay',History]] as const;
const nice=(n:number|null|undefined,d=2)=>n==null?'Unavailable':n.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
const sign=(n:number,d=1)=>(n>0?'+':'')+nice(n,d);
const monthNumber=(s:string)=>Number(s.slice(0,4))*12+Number(s.slice(5))-1;
const monthLabel=(n:number)=>`${Math.floor(n/12)}-${String(n%12+1).padStart(2,'0')}`;
const level=(r:Forecast,g:number)=>r.target==='UNRATE'?r.y_origin+g:r.y_origin*Math.exp(g/100);
function download(name:string,rows:object[]){if(!rows.length)return;const keys=Object.keys(rows[0]);const quote=(v:unknown)=>'"'+String(v??'').replaceAll('"','""')+'"';const csv=[keys,...rows.map(r=>keys.map(k=>(r as Record<string,unknown>)[k]))].map(row=>row.map(quote).join(',')).join('\n');const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8;'}));const a=document.createElement('a');a.href=url;a.download=name;a.click();URL.revokeObjectURL(url);}
function MetricNumber({label,value,sub}:{label:string;value:string;sub?:string}){return <div className="metric-number"><span>{label}</span><strong>{value}</strong>{sub&&<small>{sub}</small>}</div>}
const factorCache=new Map<string,Factor>();
type FactorTransport=Omit<Factor,'components'>&{components:(Omit<Factor['components'][number],'history'>&{history:({month:string;score:number}|[string,number])[]})[]};
function decodeFactor(v:FactorTransport):Factor{return {...v,components:v.components.map(c=>({...c,history:c.history.map(r=>Array.isArray(r)?{month:r[0],score:r[1]}:r)}))};}

export default function App(){
 const [data,setData]=useState<Data|null>(null),[error,setError]=useState('');
 const [tab,setTab]=useState('discoveries'),[target,setTarget]=useState<Target>(guide.target),[horizon,setHorizon]=useState(guide.horizon),[model,setModel]=useState(guide.model),[chosenOrigin,setOrigin]=useState(guide.origin),[period,setPeriod]=useState(guide.period),[reveal,setReveal]=useState(false);
 const [phase,setPhase]=useState<PhaseData|null>(null),[loss,setLoss]=useState<Loss>(guide.metric),[benchmarkChoice,setBenchmarkChoice]=useState<Benchmark>(guide.benchmark);
 // Replay may preview a scored month without replacing the user's latest projection.
 const previewingReplay=tab==='replay' && chosenOrigin===data?.eligibility.latest;
 const origin=previewingReplay?guide.origin:chosenOrigin;
 const studyCounts=useStudyCounts(phase?.comparisons,data);
 const [indicator,setIndicator]=useState('');
 const [factor,setFactor]=useState<Factor|null>(null),[factorError,setFactorError]=useState(''),[factorIndex,setFactorIndex]=useState(0),[component,setComponent]=useState(0);
 useEffect(()=>{fetch('./data/research.json').then(r=>{if(!r.ok)throw Error(`Research bundle unavailable (${r.status})`);return r.json()}).then(setData).catch(e=>setError(String(e)))},[]);
 useEffect(()=>setReveal(false),[target,horizon,model,origin,tab]);
 useEffect(()=>{fetch('./data/phase2.json').then(r=>{if(!r.ok)throw Error('Phase II evidence unavailable');return r.json()}).then(r=>setPhase(decodePhase(r))).catch(e=>setError(String(e)))},[]);
 const selected=data?.forecasts.find(r=>r.target===target&&r.horizon===horizon&&r.model_id===model&&r.origin===origin);
 const baseline=data?.forecasts.find(r=>r.target===target&&r.horizon===horizon&&r.model_id==='ar'&&r.origin===origin);
 const ids=selected?.fit_ids?.split(';')??[];const fitId=ids[Math.min(factorIndex,ids.length-1)];
 useEffect(()=>{setFactorIndex(0);setComponent(0)},[model,target]);
 const needFit=tab==='inspector'||(tab==='discoveries'&&!!indicator);
 useEffect(()=>{setFactor(null);setFactorError('');if(!fitId||!needFit)return;const cached=factorCache.get(fitId);if(cached){setFactor(cached);return;}const controller=new AbortController();fetch(`./data/factors/${fitId}.json`,{signal:controller.signal}).then(r=>{if(!r.ok)throw Error('This recorded factor fit could not be loaded. Choose another origin or reload.');return r.json()}).then((raw:FactorTransport)=>{const v=decodeFactor(raw);factorCache.set(fitId,v);setFactor(v)}).catch(e=>{if(e.name!=='AbortError')setFactorError(String(e))});return()=>controller.abort();},[fitId,needFit]);
 const lookup=useMemo(()=>new Map(data?.metrics.map(r=>[`${r.target}|${r.horizon}|${r.model_id}|${r.period}`,r])??[]),[data]);
 if(error)return <main className="load-state"><h1>Unable to open MacroSignal</h1><p>{error}</p><button onClick={()=>location.reload()}>Retry loading</button></main>;
 if(!data||!phase)return <main className="load-state"><Activity size={32}/><h1>Opening the research atlas</h1><p>Loading the recorded forecasts and their provenance…</p></main>;
 const changeUnit=target==='UNRATE'?'percentage points':'log points';const D=data;const T=D.manifest.targets[target];const label=(id:string)=>names[id]??D.groups[id.replace('domain_','')];
 const origins=[...D.eligibility.test,D.eligibility.latest];const originIndex=D.eligibility.test.indexOf(origin);
 const go=(name:string)=>setTab(name);
 const reset=()=>{setIndicator('');setFactorIndex(0);setComponent(0);update(guide,'discoveries');setReveal(false)};
 const state:State={target,horizon,model,origin,period,metric:loss,benchmark:benchmarkChoice};
 const update=(v:Partial<State>,next?:string)=>{if(tab==='replay'||next==='replay')setReveal(false);if((v.target&&v.target!==target)||(v.model&&v.model!==model)||v===guide)setIndicator('');if(v.target)setTarget(v.target);if(v.horizon)setHorizon(v.horizon);if(v.model)setModel(v.model);if(v.origin)setOrigin(v.origin);if(v.period)setPeriod(v.period);if(v.metric)setLoss(v.metric);if(v.benchmark)setBenchmarkChoice(v.benchmark);if(next)go(next)};
 const shared={data:D,phase,state,update};
 const chooseIndicator=(id:string,group?:number)=>{
  setIndicator(id);
  if(model==='joint8'&&group)setFactorIndex(group-1);
 };
 // Global1 and Global3 share a saved fit. Scope it before reading any of its
 // statistics, projections or weights, including the first render after a switch.
 const components=factor?.fit_id===fitId && factor
   ? factor.components.filter(c=>model==='global3' || c.metadata.component===1)
   : [];
 const currentComponent=components[component] ?? components[0];
 const indicatorWeight=currentComponent?.weights.find(w=>w.series_id===indicator);
 const weights=currentComponent?.weights.map(w=>({...w,description:D.catalog.find(s=>s.series_id===w.series_id)?.description??w.series_id})).sort((a,b)=>Math.abs(b.weight)-Math.abs(a.weight));
 const footerText='Revised-data pseudo-out-of-sample study. Publication lags and historical revisions are not reconstructed.';

 function forecastView(replay:boolean){
  if(!selected||!baseline)return <div className="empty"><h2>Forecast unavailable</h2><p>This selection has no stored forecast. Choose an eligible origin.</p></div>;
  const s=selected,b=baseline,z=D.forecasts.find(r=>r.target===target&&r.horizon===horizon&&r.model_id==='zero'&&r.origin===origin)!;const actualVisible=!replay||reveal;const hasActual=s.actual!==null&&actualVisible;
  const dataHistory=D.levels.filter(r=>r.month<=origin&&monthNumber(r.month)>=monthNumber(origin)-60).map(r=>({month:r.month,x:monthNumber(r.month),value:r[target]}));
  const end=monthNumber(s.endpoint),low=s.interval_low===null?null:level(s,s.interval_low),high=s.interval_high===null?null:level(s,s.interval_high);
  const vals=dataHistory.map(r=>r.value).filter((v):v is number=>v!==null).concat([s.implied_endpoint,b.implied_endpoint,z.implied_endpoint],low===null?[]:[low],high===null?[]:[high],hasActual?[level(s,s.actual!)]:[]);
  const min=Math.min(...vals),max=Math.max(...vals),pad=Math.max((max-min)*.12,.25);
  return <>
   <div className="section-heading"><div><p className="eyebrow">{replay?'A forecast before the outcome':'Recorded direct forecast'}</p><h2>{T.name} at {s.endpoint}</h2><p>Origin {origin} → {horizon}-month endpoint · {T.level_unit}, seasonally adjusted</p></div><button className="text-button" onClick={()=>download(`forecast-${target}-${origin}.csv`,[...new Map([s,b,z].map(r=>[r.model_id,r])).values()].map(r=>actualVisible?r:{...r,actual:null,error:null}))}><ArrowDownToLine size={16}/>Download comparison</button></div>
   {replay&&<div className="replay-toolbar"><div className="stepper"><button aria-label="Previous origin" disabled={originIndex<=0} onClick={()=>setOrigin(D.eligibility.test[originIndex-1])}><ChevronLeft size={18}/></button><input aria-label="Replay origin" type="range" min={0} max={D.eligibility.test.length-1} value={Math.max(originIndex,0)} onChange={e=>setOrigin(D.eligibility.test[+e.target.value])}/><button aria-label="Next origin" disabled={originIndex>=D.eligibility.test.length-1} onClick={()=>setOrigin(D.eligibility.test[originIndex+1])}><ChevronRight size={18}/></button><strong>{origin}</strong></div><div className="presets"><button onClick={()=>update({origin:'2008-09'})}>2008 crisis</button><button onClick={()=>update({origin:'2015-01'})}>2015</button><button onClick={()=>update({origin:'2020-04'})}>2020 shock</button><button onClick={()=>update({origin:'2022-01'})}>2022</button></div><button className="primary" onClick={()=>setReveal(v=>!v)}>{reveal?<EyeOff size={16}/>:<Eye size={16}/>} {reveal?'Hide outcome':'Reveal outcome'}</button></div>}
   {s.split==='latest'&&<div className="notice" data-testid="latest-notice">Latest eligible origin · {s.endpoint_beyond_data?'Endpoint extends beyond the pinned observations.':'Historical-origin projection: this endpoint is already within the pinned observations.'} Actual and error are withheld from the latest set.</div>}
   <div className="forecast-layout"><div className="chart-panel"><div className="chart-legend"><span><i className="dot navy"/>Observed through origin</span><span><i className="dot teal"/>{label(model)}</span><span><i className="dot orange"/>AR endpoint</span><span><i className="dot" style={{background:"#6b758e"}}/>Zero endpoint</span>{hasActual&&<span data-testid="actual-legend"><i className="dot purple"/>Realized endpoint</span>}</div><div className="chart large" data-testid="forecast-chart"><ResponsiveContainer width="100%" height="100%"><LineChart data={dataHistory} margin={{top:25,right:45,bottom:20,left:5}}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="x" type="number" domain={[dataHistory[0].x,end+1]} tickFormatter={v=>monthLabel(v).slice(0,7)} tickCount={5} allowDecimals={false}/><YAxis domain={[min-pad,max+pad]} tickFormatter={v=>nice(v,1)} width={65}/><Tooltip labelFormatter={v=>monthLabel(Number(v))} formatter={v=>[nice(Number(v),3),T.level_unit]}/><Line dataKey="value" stroke="#263e4c" strokeWidth={2} dot={false} connectNulls={false} isAnimationActive={false}/><ReferenceLine x={monthNumber(origin)} stroke="#87959b" strokeDasharray="4 4" label={{value:'Origin',position:'insideTopLeft'}}/>{low!==null&&high!==null&&<ReferenceLine segment={[{x:end,y:low},{x:end,y:high}]} stroke="#087f8c" strokeWidth={6} strokeOpacity={.35}/>}<ReferenceDot x={end} y={s.implied_endpoint} r={6} fill="#087f8c" stroke="white"/><ReferenceDot x={end} y={z.implied_endpoint} r={5} fill="#6b758e" stroke="white"/><ReferenceDot x={end} y={b.implied_endpoint} r={5} fill="#b05228" stroke="white"/>{hasActual&&<ReferenceDot x={end} y={level(s,s.actual!)} r={5} fill="#8b3d76" stroke="white"/>}</LineChart></ResponsiveContainer></div><p className="caption">Points are direct endpoint forecasts. The vertical band is a nominal 80% empirical interval. There is no predicted monthly path between origin and endpoint.</p></div>
   <aside className="evidence forecast-summary"><p className="eyebrow">COMPETING ENDPOINT PREDICTIONS</p><table className="quick-comparison" data-testid="forecast-predictions"><caption>Change: {target==='UNRATE'?s.unit:'log points (100 × ln ratio)'} · level: {T.level_unit}</caption><thead><tr><th>Model</th><th>Change</th><th>Level</th></tr></thead><tbody>{[...new Map([s,b,z].map(r=>[r.model_id,r])).values()].map(r=><tr key={r.model_id}><th>{label(r.model_id)}</th><td>{sign(r.yhat,3)}</td><td>{nice(r.implied_endpoint,3)}</td></tr>)}</tbody></table>{hasActual?<div className="outcome" data-testid="revealed-outcome"><strong>Realized change: {sign(s.actual!,3)}</strong><span>Error: {sign(s.error!,3)} {changeUnit}</span><span>AR error: {sign(b.error!,3)} {changeUnit}</span><span>Zero error: {sign(z.error!,3)} {changeUnit}</span></div>:<div className="outcome muted" data-testid="withheld-outcome">{replay?'Outcome hidden. Reveal it to compare the errors.':'Latest projection: actual and error are unscored.'}</div>}{s.impossible_endpoint&&<p className="warning">This statistical endpoint is outside the feasible range; it has not been clipped.</p>}</aside></div>
   {replay&&<ReplayGuide {...shared} reveal={reveal} part="interpretation"/>}
   <details className="forecast-details" open={!replay}><summary>Exact forecasts, intervals and training details</summary><p className="caption">Training rows: {s.n_train} complete regression anchors · training cutoff: {s.cutoff}</p><p className="scroll-cue">Scroll the table sideways for intervals and outcomes.</p><div className="table-scroll" tabIndex={0} role="region" aria-label="Forecast details"><table className="forecast-comparison" data-testid="forecast-comparison"><caption>Direct endpoint comparison · changes in {changeUnit}; levels in {T.level_unit}</caption><thead><tr><th>Model</th><th>Change</th><th>Implied level</th><th>80% interval (change)</th><th>Realized change</th></tr></thead><tbody>{[...new Map([s,b,z].map(r=>[r.model_id,r])).values()].map(r=><tr key={r.model_id}><th>{label(r.model_id)}</th><td>{sign(r.yhat,4)}</td><td>{nice(r.implied_endpoint,4)}</td><td>{r.interval_low===null?'Unavailable':`${nice(r.interval_low,3)} to ${nice(r.interval_high,3)}`}</td><td>{hasActual?nice(r.actual,4):'Withheld'}</td></tr>)}</tbody></table></div>
   <div className="interval-note"><Info size={19}/><div><strong>{s.interval_status==='calibrated'?`Empirical interval: ${nice(s.interval_low,3)} to ${nice(s.interval_high,3)} ${changeUnit}`:'Interval unavailable: fewer than 60 matured errors'}</strong><p>{s.calibration_n} earlier matured forecast errors. Nominal 80% coverage is not guaranteed. Observed full-test coverage for this model/task is {nice((lookup.get(`${target}|${horizon}|${model}|all`)?.interval_coverage??0)*100,1)}%. {replay?'That coverage is a retrospective diagnostic, not information available at this replay origin.':''}</p>{target==='UNRATE'&&<CoverageNote/>}</div></div></details>
  </>
 }

 return <><header className="topbar"><a className="brand" href="#" onClick={e=>{e.preventDefault();go('discoveries')}}><span className="brand-icon"><Activity size={22}/></span>MacroSignal<span className="brand-tag">RESEARCH ATLAS</span></a><div className="top-meta"><span className="status-dot"/>FRED-MD · November 2026<span className="course">CSCI E-116</span></div></header>
 <main className={`app-main view-${tab}`}>
 <nav className="tabs" role="tablist" aria-label="Research views">
    {tabs.map(([id,title,Icon],i)=><button role="tab" id={'tab-'+id} aria-controls="research-view"
      aria-selected={tab===id} tabIndex={tab===id?0:-1} className={tab===id?'active':''}
      key={id} onClick={()=>go(id)} onKeyDown={event=>{
        const destinations:Record<string,number>={
          ArrowRight:(i+1)%tabs.length, ArrowLeft:(i+tabs.length-1)%tabs.length,
          Home:0, End:tabs.length-1
        };
        const next=destinations[event.key];
        if(next===undefined)return;
        event.preventDefault();
        const nextId=tabs[next][0];
        go(nextId);
        document.getElementById('tab-'+nextId)?.focus();
      }}><Icon size={17}/>{title}</button>)}
  </nav>
  {tab==='discoveries'&&<StudyIntro counts={studyCounts} origins={D.eligibility.test.length}/>}
  {previewingReplay&&<p className="notice" role="status" data-testid="replay-preview">
    Replay requires a scored origin. The {chosenOrigin} projection is unscored, so you’re previewing {origin}.
    Return to Forecast lab to restore {chosenOrigin}, or choose another origin here.
  </p>}
 {tab!=='discoveries'&&<h1 className="sr-only">{tabs.find(t=>t[0]===tab)?.[1]}</h1>}
 <div className="controls context-controls" role="group" aria-label="Explore economic forecasts">
 <label>Outcome<select aria-label="Outcome" value={target} onChange={e=>update({target:e.target.value as Target})}>{Object.entries(D.manifest.targets).map(([id,v])=><option key={id} value={id}>{v.name}</option>)}</select></label>
 <label>Horizon<select aria-label="Horizon" value={horizon} onChange={e=>update({horizon:+e.target.value})}>{horizons.map(h=><option key={h} value={h}>{h} {h===1?'month':'months'}</option>)}</select></label>
 <label>{tab==='network'?'Economic domain':'Economic domain / model'}
   <select data-testid="model-select" aria-label={tab==='network'?'Economic domain':'Economic domain / model'} title={label(model)} value={model} onChange={e=>update({model:e.target.value})}>
     {tab==='network'&&!model.startsWith('domain_')&&<option disabled value={model}>Choose a domain</option>}
     <optgroup label="Economic domains">{Object.entries(D.groups).map(([g,n])=><option key={g} value={'domain_'+g}>{n}</option>)}</optgroup>
     {tab!=='network'&&<optgroup label="Benchmarks and combined models">{Object.entries(names).map(([m,n])=><option key={m} value={m}>{n}</option>)}</optgroup>}
   </select>
 </label>
 {['discoveries','inspector'].includes(tab)&&<IndicatorChoice data={D} target={target} model={model} selected={indicator} change={chooseIndicator}/>}
 {['discoveries','lab','replay','inspector'].includes(tab)&&<label>Forecast origin<select aria-label="Forecast origin" value={origin} onChange={e=>update({origin:e.target.value})}>{(tab==='replay'?D.eligibility.test:origins).map(o=><option key={o} value={o}>{o}{o===D.eligibility.latest?' · latest':''}</option>)}</select></label>}
 {['atlas','network','lab'].includes(tab)&&<ComparisonControls state={state} update={update} showPeriod={tab!=='lab'}/>}
 <button className="reset" title="Reset selections" onClick={reset}><RotateCcw size={17}/><span>Reset</span></button></div>
 {indicator&&['discoveries','inspector'].includes(tab)&&<div className="indicator-evidence" data-testid="indicator-evidence" aria-live="polite">
   <div><strong>{indicator} · {D.catalog.find(r=>r.series_id===indicator)?.description}</strong>
   <p>{indicatorWeight?<>PC {currentComponent!.metadata.component} weight <b>{nice(indicatorWeight.weight,5)}</b> · Training through {currentComponent!.metadata.cutoff} · {indicatorWeight.imputation_count} imputed months</>:factorError||'Loading the selected fit…'}</p>
   <small>The selected series is one input. The forecast uses the complete information set.</small></div>
   {tab==='discoveries'&&<button className="text-button" onClick={()=>go('inspector')}>Inspect factor</button>}
   <button className="text-button" onClick={()=>chooseIndicator('')}>Show all indicators</button>
 </div>}
 {tab!=='discoveries'&&<>
 <div className="selection-line">{['atlas','network'].includes(tab)?<span>{tab==='network'?'Eight domains × three targets':T.name} · {horizon}-month horizon · {period==='all'?'full test':periodLabel(period)+' forecast origins'}</span>:<><span>{T.name} · {changeUnit} over {horizon} {horizon===1?'month':'months'}</span><span>Origin {origin} → endpoint {selected?.endpoint??'unavailable'}</span></>}</div></>}
 <section className="view" role="tabpanel" id="research-view" aria-labelledby={'tab-'+tab}>
 {tab==='discoveries'&&<Discoveries {...shared} label={label} counts={studyCounts}/>}
 {tab==='network'&&<Network {...shared}/>}
 {tab==='atlas'&&<Atlas {...shared}/>}
 {tab==='lab'&&<>{forecastView(false)}<RollingPerformance {...shared}/></>}
 {tab==='replay'&&<><ReplayGuide {...shared} reveal={reveal} part="episodes"/>{forecastView(true)}</>}
 {tab==='inspector'&&<><div className="section-heading"><div><p className="eyebrow">INSIDE THE RECORDED COMPONENT</p><h2>What is this factor measuring?</h2><p>{label(model)} · {T.name} · origin {origin} · horizon {horizon} {horizon===1?'month':'months'}</p></div>{weights&&currentComponent&&<button className="text-button" onClick={()=>download(`${fitId}-PC${currentComponent.metadata.component}-weights.csv`,weights)}><ArrowDownToLine size={16}/>Export all PC{currentComponent.metadata.component} weights</button>}</div>{!ids.length?<div className="empty"><Layers3 size={30}/><h3>This benchmark has no factor</h3><p>Choose an economic domain, global PCA, or joint domains to inspect its recorded component.</p></div>:<>{ids.length>1&&<label className="inline-select">Joint-model component<select aria-label="Joint-model component" value={factorIndex} onChange={e=>{setIndicator('');setFactorIndex(+e.target.value)}}>{ids.map((id,i)=><option key={id} value={i}>{D.groups[id.split('_').at(-1)!]}</option>)}</select></label>}{factorError?<div role="alert" className="notice">{factorError}</div>:!factor||!currentComponent?<p className="loading-factor">Loading saved fit {fitId}…</p>:<>{components.length>1&&<label className="inline-select">Component<select aria-label="Component" value={component} onChange={e=>setComponent(+e.target.value)}>{components.map((_,i)=><option key={i} value={i}>Principal component {i+1}</option>)}</select></label>}{model==='global1'&&<p className="caption" data-testid="global1-scope">Global1 uses only PC1 of the shared global fit.</p>}<div className="factor-stats"><MetricNumber label="Explained predictor variance" value={nice(currentComponent!.metadata.variance_ratio*100,1)+'%'} sub="Variance explained is not forecast accuracy"/><MetricNumber label="PCA fit ends" value={currentComponent!.metadata.cutoff} sub={`${currentComponent!.metadata.n_fit} PCA calendar months`}/><MetricNumber label="Constituent series" value={String(weights!.length)} sub="Exact target excluded"/></div><div className="two-charts"><div><h3>Largest signed weights</h3><p className="caption">Eigenvector coefficients · largest absolute weights shown</p><div className="chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={weights!.slice(0,10)} layout="vertical" margin={{left:12,right:20}}><XAxis type="number" tickFormatter={v=>nice(v,2)}/><YAxis type="category" dataKey="series_id" width={Math.max(92, ...weights!.slice(0,10).map(w=>w.series_id.length*8+18))} tick={{fontSize:12,fontFamily:'monospace'}} interval={0}/><Tooltip formatter={v=>nice(Number(v),3)}/><ReferenceLine x={0} stroke="#61727a"/><Bar dataKey="weight" isAnimationActive={false}>{weights!.slice(0,10).map(w=><Cell key={w.series_id} fill={w.weight<0?'#ad4b22':'#126b87'}/>)}</Bar></BarChart></ResponsiveContainer></div></div><div><h3>One fit, one consistent history</h3><p className="caption">Scores projected with this fit's saved parameters, through {origin}</p><div className="chart"><ResponsiveContainer width="100%" height="100%"><LineChart data={currentComponent!.history.filter(r=>r.month<=origin).map(r=>({...r,x:monthNumber(r.month)}))} margin={{left:5,right:20}}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="x" type="number" domain={['dataMin','dataMax']} tickFormatter={v=>monthLabel(v).slice(0,4)}/><YAxis width={45}/><Tooltip labelFormatter={v=>monthLabel(Number(v))} formatter={v=>nice(Number(v),3)}/><ReferenceLine y={0} stroke="#87959b"/><ReferenceLine x={monthNumber(currentComponent!.metadata.cutoff)} stroke="#ad4b22" strokeDasharray="4 4"/><Line dataKey="score" stroke="#126b87" dot={false} strokeWidth={1.6} isAnimationActive={false}/></LineChart></ResponsiveContainer></div></div></div><p className="note">The component sign is arbitrary. For consistency, the largest absolute weight is positive. A positive score does not establish a causal economic effect. The dashed line marks the training cutoff.</p><details className="constituents" open><summary>{indicator?'Selected indicator':'All constituent series'} and training missingness</summary><p className="scroll-cue">Scroll the table sideways for weights and training statistics.</p><div className="table-scroll" tabIndex={0} role="region" aria-label="Component weights and training statistics"><table><thead><tr><th>Series</th><th>Description</th><th>Weight</th><th>Training mean</th><th>Training SD</th><th>Imputed months</th></tr></thead><tbody>{weights!.filter(w=>!indicator||w.series_id===indicator).map(w=><tr key={w.series_id}><th>{w.series_id}</th><td>{w.description}</td><td>{nice(w.weight,5)}</td><td>{nice(w.mean,5)}</td><td>{nice(w.std,5)}</td><td>{w.imputation_count} / {currentComponent!.metadata.n_fit}</td></tr>)}</tbody></table></div></details><p className="technical">Fit ID: {fitId} · No refit occurs in this application.</p></>}</>}</>}
 </section>
 <details className="methods">
   <summary><Info size={17}/>Method & data <span>Source, validation and downloads</span></summary>
   <div className="method-grid"><MethodNotes footerText={footerText}/></div>
   <CoverageNote/>
   <div className="method-credit"><p>Source: <a href="https://www.stlouisfed.org/research/economists/mccracken/fred-databases" target="_blank" rel="noreferrer">Federal Reserve Bank of St. Louis, FRED-MD</a>. Independent CSCI E-116 analysis. ChatGPT helped frame questions and review the narrative. OpenAI Codex assisted implementation, testing, analysis, graphics and drafting. Conventional statistical models generated the forecasts.</p></div>
   {tab==='replay'&&<p className="notice" id="ledger-warning">Spoiler warning · The complete forecast ledger includes realized outcomes, even before reveal. Use Download comparison for the current replay.</p>}
   <div className="downloads">{[
     ['metrics.csv','All metrics'],['scored_forecasts.csv','Forecast ledger'],['series_catalog.csv','Series catalog'],
     ['transformation_audit.csv','Transformation audit'],['experiment.yaml','Frozen specification'],
     ['exclusions.csv','Eligibility exclusions'],['run_manifest.json','Run provenance'],['forecast_freeze.json','Pre-test freeze']
   ].map(([file,title])=><a key={file} href={'./data/'+file}
      aria-describedby={tab==='replay' && file==='scored_forecasts.csv'?'ledger-warning':undefined}
      download><ArrowDownToLine size={14}/>{title}</a>)}</div>
   <p className="technical">Run {D.manifest.run_id} · commit {D.manifest.git_commit.slice(0,12)} · manifest SHA-256 {D.manifest_hash}</p>
 </details>
 <footer><span>MacroSignal / CSCI E-116 / December 2026</span><span>{footerText}</span></footer></main></>
}
