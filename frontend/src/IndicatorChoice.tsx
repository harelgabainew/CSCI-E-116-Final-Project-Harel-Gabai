import type {Data,Target} from './types';

interface Props {
 data:Data; target:Target; model:string; selected:string;
 change:(id:string,group?:number)=>void;
}

/** Only series actually admitted to this target's fixed factor model. */
export function IndicatorChoice({data,target,model,selected,change}:Props){
 const eligible=new Set(data.eligibility.eligible[target]);
 const groups=Object.entries(data.groups).filter(([g])=>!model.startsWith('domain_')||model==='domain_'+g);
 const series=data.catalog.filter(r=>eligible.has(r.series_id)&&groups.some(([g])=>Number(g)===r.group));
 const noFactors=model==='ar'||model==='zero';
 return <label>Underlying indicator
   <select aria-label="Underlying indicator" disabled={noFactors} value={selected}
     onChange={e=>change(e.target.value,series.find(s=>s.series_id===e.target.value)?.group)}>
     <option value="">{noFactors?'No factor in this model':'All '+series.length+' indicators'}</option>
     {!noFactors&&groups.map(([g,name])=><optgroup label={name} key={g}>
       {series.filter(r=>r.group===Number(g)).map(r=><option key={r.series_id} value={r.series_id}>
         {r.series_id} · {r.description}
       </option>)}
     </optgroup>)}
   </select>
 </label>
}
