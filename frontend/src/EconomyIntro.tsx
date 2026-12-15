import type {State} from './Experience';
import type {Data} from './types';
import './economy.css';

export const guide:State={target:'INDPRO',horizon:12,model:'domain_4',origin:'2023-01',period:'2022-onward',metric:'rmse',benchmark:'ar'};
const shock:State={target:'UNRATE',horizon:12,model:'domain_2',origin:'2020-04',period:'all',metric:'rmse',benchmark:'zero'};
export const periodLabel=(period:string)=>period===guide.period?'Jan 2022 – Aug 2025':period;
type Props={data:Data;update:(value:Partial<State>,tab?:string)=>void};
const formatMonth=(value:string)=>new Date(value+'-01T00:00:00Z').toLocaleDateString('en-US',{month:'short',year:'numeric',timeZone:'UTC'});

function predictions(data:Data,s:State=guide) {
  const rows=data.forecasts.filter(r=>r.target===s.target&&r.origin===s.origin&&r.horizon===s.horizon);
  return [...new Set([s.model,'ar','zero'])].map(id=>rows.find(r=>r.model_id===id)!);
}

export function EconomyIntro({data,update,state:s,label}:Props & {state:State;label:(id:string)=>string}){
  const rows=predictions(data,s);
  const min=Math.min(0,...rows.map(r=>r.yhat));
  const max=Math.max(0,...rows.map(r=>r.yhat));
  const scale=(v:number)=>100*(v-min)/(max-min||1);
  const example=s.target===guide.target&&s.horizon===guide.horizon&&s.model===guide.model&&s.origin===guide.origin;
  const latest=rows[0].split==='latest';
  const name=data.manifest.targets[s.target].name;
  const domain=s.model.startsWith('domain_');
  const when=formatMonth(s.origin);
  return <>
    <section className="discovery-lead economy">
      <div>
        {example?<><p className="eyebrow">Guided example · AI and the economy · January 2023</p>
          <h2>What could orders tell us about production?</h2>
          <p>Investment in AI computing could lift equipment orders. Compare the recorded production forecast with AR and zero change.</p>
          <p className="scope">FRED-MD does not measure AI adoption or AI investment directly. We cannot simulate adoption or identify its causal effects.</p>
        </>:<>
          <p className="eyebrow">{latest?'LATEST UNSCORED PROJECTION':'RETROSPECTIVE FORECAST'} · {when}</p>
          <h2>How might {name.toLowerCase()} change by {formatMonth(rows[0].endpoint)}?</h2>
          <p><strong>{label(s.model)}</strong> is selected for this {s.horizon}-month forecast. Compare it with the other predictions. Use the Atlas to compare errors across many forecast origins.</p>
          <p className="scope">{latest?'The latest projection is unscored. Open Forecast lab for its interval and training details.':domain?'Inspect the indicators behind the factor or replay this forecast before seeing the outcome.':'The chart shows each model once. Choose an economic domain to inspect its underlying indicators.'}</p>
        </>}
        <div className="guide-actions">
          <button className="primary" onClick={()=>update({},latest?'lab':'replay')}>{latest?'Open projection':example?'Replay January 2023':'Replay '+when}</button>
          {domain?<button onClick={()=>update(example?{period:guide.period}:{},'network')}>Compare all three outcomes</button>:
          !latest&&<button onClick={()=>update({},'lab')}>Open forecast lab</button>}
          <button onClick={()=>update({period:'all'},'atlas')}>Full test · {data.eligibility.test.length} origins</button>
        </div>
      </div>
      <figure data-testid="guide-forecasts">
        <figcaption>{name}</figcaption>
        <div>{when} → {formatMonth(rows[0].endpoint)} · {s.horizon} {s.horizon===1?'month':'months'}</div>
        <p>Forecast change in {s.target==='UNRATE'?'percentage points':'log points (100 × ln ratio)'}</p>
        {rows.map(r=><div className="guide-row" key={r.model_id} data-model={r.model_id}>
          <span>{r.model_id==='ar'?'Target history (AR)':label(r.model_id)}</span>
          <b>{r.yhat>0?'+':''}{r.yhat.toFixed(3)}</b>
          <div aria-hidden="true"><i style={{left:Math.min(scale(0),scale(r.yhat))+'%',width:Math.abs(scale(r.yhat)-scale(0))+'%'}}/>
          <em style={{left:scale(0)+'%'}}/></div>
        </div>)}
        <small>{example?'This group includes nondefense capital goods orders, a broad measure of equipment demand.':'The vertical tick marks zero change. These are direct endpoint forecasts from the fixed study.'}</small>
      </figure>
    </section>
    <div className="guide-links">
      <button onClick={()=>update({period:guide.period},'atlas')}>Compare forecasts · {periodLabel(guide.period)} origins</button>
      {!example&&<button onClick={()=>update(guide)}>AI and the economy · January 2023</button>}
      <button onClick={()=>update(shock,'replay')}>Investigate April 2020</button>
    </div>
  </>;
}

export function ProductionResult({data,update}:Props){
  const rows=predictions(data);
  const closest=rows.reduce((a,b)=>Math.abs(a.error!)<Math.abs(b.error!)?a:b);
  return <div className="replay-explanation" data-testid="guide-result">
    <h3>{closest.model_id==='zero'?'Zero change':closest.model_id==='ar'?'Target history':'The orders factor'} came closest</h3>
    <p>Production fell while both fitted models predicted growth. One miss cannot tell us how the models rank across many forecasts or what caused the change. Switch between AR and zero change, then try another horizon or loss function.</p>
    <button className="text-button" onClick={()=>update(guide,'atlas')}>Compare across {periodLabel(guide.period)} origins</button>
  </div>;
}
