import {useMemo} from 'react';
import type {Comparison} from './Experience';
import type {Data,Target} from './types';

// Only single-domain comparisons enter the study-wide counts. Use the saved
// losses and signs, never rounded percentages or the current UI selection.
export function useStudyCounts(rows:Comparison[] | undefined,data:Data | null){
  return useMemo(()=>{
    if(!rows || !data)return [];
    const domains=rows.filter(r=>r.metric==='rmse' && r.model_id.startsWith('domain_'));
    return (Object.keys(data.manifest.targets) as Target[]).map(target=>{
      const sample=domains.filter(r=>r.target===target);
      const full=sample.filter(r=>r.period==='all' && r.benchmark==='ar');
      const wins=sample.filter(r=>r.period==='all' && r.benchmark==='both' && r.model_loss<r.benchmark_loss);
      const changing=full.filter(cell=>{
        const periods=sample.filter(r=>r.model_id===cell.model_id && r.horizon===cell.horizon &&
          r.period!=='all' && r.benchmark==='ar');
        return periods.some(r=>r.skill_pct<0) && periods.some(r=>r.skill_pct>0);
      });
      return {target,name:data.manifest.targets[target].name,cells:full.length,
        ar:full.filter(r=>r.model_loss<r.benchmark_loss).length,
        both:wins.length,small:wins.filter(r=>r.skill_pct<1).length,changing:changing.length};
    });
  },[rows,data]);
}
type Counts=ReturnType<typeof useStudyCounts>;
const total=(rows:Counts,key:'cells'|'ar'|'both'|'small'|'changing')=>rows.reduce((n,r)=>n+r[key],0);

export function StudyIntro({counts,origins}:{counts:Counts;origins:number}){
  return <section className="study-intro" aria-labelledby="study-question">
    <div>
      <h1 id="study-question">When does more economic information improve forecasting?</h1>
      <p>MacroSignal tests whether eight economic domains improve forecasts of industrial production, consumer prices (CPI) and unemployment across horizons and historical periods.</p>
    </div>
    <div className="study-result" data-testid="study-result">
      <p className="eyebrow">Study-wide RMSE · {origins} matched test origins</p>
      <p><strong>{total(counts,'ar')} of {total(counts,'cells')}</strong> domain comparisons beat AR. Only <strong>{total(counts,'both')}</strong> beat both baselines.</p>
      <p>All eight wins were for CPI, with {total(counts,'small')} gains below 1%.</p>
    </div>
  </section>;
}

export function CountBreakdown({counts,instability}:{counts:Counts;instability:boolean}){
  return <details className="count-breakdown" data-testid={instability?'sign-counts':'benchmark-counts'}>
    <summary>How the {total(counts,'cells')} comparisons add up</summary>
    <p>Each outcome has eight domains × four horizons. The two baselines and all combined models, including Global3, are outside this count.</p>
    <table>
      <caption>{instability?'Changes in RMSE skill sign against AR':'Lower full-test RMSE over 221 matched origins'}</caption>
      <thead><tr><th scope="col">Outcome</th><th scope="col">Cells</th>
        {instability?<th scope="col">Changed sign</th>:<><th scope="col">Beat AR</th><th scope="col">Beat both</th></>}
      </tr></thead>
      <tbody>{counts.map(r=><tr key={r.target}><th scope="row">{r.name}</th><td>{r.cells}</td>
        {instability?<td>{r.changing}</td>:<><td>{r.ar}</td><td>{r.both}</td></>}</tr>)}</tbody>
      <tfoot><tr><th scope="row">Total</th><td>{total(counts,'cells')}</td>
        {instability?<td>{total(counts,'changing')}</td>:<><td>{total(counts,'ar')}</td><td>{total(counts,'both')}</td></>}</tr></tfoot>
    </table>
    <p>{instability?'Count a cell once if its skill was positive in one period and negative in another across 2007–09, 2010–19, 2020–21 and 2022–25.':'A win against both requires lower RMSE than the better of AR and zero change. Seven of the eight CPI gains were below 1%.'}</p>
  </details>;
}

export function CoverageNote(){
  return <details className="coverage-note">
    <summary>Unemployment · zero-change interval boundaries</summary>
    <p>Published coverage includes both endpoints using the original binary floating-point comparisons. A change that looks equal to a bound can lie just outside it in memory. Exact decimal arithmetic at the source precision counts 12 additional forecast rows as covered across the four horizons.</p>
    <table>
      <caption>Zero-change benchmark · 221 test origins per horizon</caption>
      <thead><tr><th>Horizon</th><th>Published</th><th>Exact decimal sensitivity</th></tr></thead>
      <tbody>{[['1 month','81.0%','82.8%'],['3 months','73.3%','74.7%'],['6 months','69.2%','70.6%'],['12 months','58.8%','59.7%']].map(([h,a,b])=>
        <tr key={h}><th scope="row">{h}</th><td>{a}</td><td>{b}</td></tr>)}</tbody>
    </table>
    <p>The published column remains official. The sensitivity leaves point forecasts, MAE, RMSE, skill and the principal findings unchanged.</p>
  </details>;
}

export function MethodNotes({footerText}:{footerText:string}){
  return <>
    <div>
      <h3>From indicators to factors</h3>
      <p>FRED-MD assigns one of seven rules to each series. Codes 1–3 use the level, first difference or second difference. Codes 4–6 apply the same choices to the natural log. Code 7 differences the monthly proportional change. These transformations can reduce trends and stabilize scale without guaranteeing stationarity.</p>
      <p>At origin t, the expanding predictor window runs from January 1980 through t−h. For each series we use only observed training values to estimate its mean and standard deviation. Filling missing values with that mean gives zero after standardization.</p>
      <p>Full-SVD principal component analysis (PCA) compresses the predictors into scores that capture variance. Forecast accuracy plays no part in choosing the weights. A domain supplies PC1, Global1 uses global PC1, Global3 uses global PCs 1–3 and Joint8 uses one PC per domain.</p>
      <h3>Direct regression at each horizon</h3>
      <div className="model-equation">G(t,h) = a(h) + b(h)′R(t) + c(h)′F(t) + error</div>
      <p>G is the cumulative change from t to t+h. Production and CPI use 100 × the natural log of the level ratio. Unemployment uses percentage points. All three targets are seasonally adjusted.</p>
      <p>R(t) contains the current monthly target change and five preceding changes. F(t) contains the selected factors. Each horizon has a separately estimated regression. AR drops the factor term. Zero change predicts zero directly.</p>
    </div>
    <div>
      <h3>A fixed chronological comparison</h3>
      <p>We screened 126 series over 1980–1998 and retained 125 candidates. Excluding the target itself leaves 124 potential predictors per outcome. Development covered 2000–2005. The test uses 221 matched origins from January 2007 to August 2025, after five eligibility exclusions through October 2025.</p>
      <p>Training anchors end at t−h so each label has matured by t. PCA counts calendar months, including months with imputed predictors. Regression counts only anchors with complete target history and a known outcome. Those totals can differ.</p>
      <h3>Reading the evidence</h3>
      <p>{footerText} The study uses a single November 2026 vintage. Overlapping forecast outcomes create dependent errors. The 96 comparisons are correlated and descriptive, with no adjustment for multiple testing. Rankings establish neither causation nor future superiority.</p>
      <p>Intervals use the 10th and 90th percentiles of at least 60 earlier matured errors. Rolling windows cover 36 matched origins. September 2026 is the latest eligible origin because October fails the predictor coverage rule.</p>
    </div>
  </>;
}
