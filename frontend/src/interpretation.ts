/** Explain aggregate loss comparisons without implying a per-origin oracle. */
export function formatSkill(value:number):string {
 const magnitude=Math.abs(value);
 if(magnitude>0&&magnitude<0.0000005)return (value>0?'+':'')+value.toExponential(2);
 const digits=magnitude>0&&magnitude<0.00005?6:magnitude>0&&magnitude<0.005?4:2;
 return (value>0?'+':'')+value.toLocaleString('en-US',{minimumFractionDigits:digits,maximumFractionDigits:digits});
}

export function describeSkill(value:number,metric:'rmse'|'mae',benchmark:'ar'|'zero'|'both'):string {
 const loss=metric.toUpperCase();
 const comparator=benchmark==='both'?(value>0?'both baselines':'the better-performing baseline'):benchmark==='ar'?'AR':'zero change';
 if(value===0)return `Equal ${loss} to ${comparator} on this evaluation sample.`;
 if(Math.abs(value)<0.005)return `Approximately equal ${loss}; ${formatSkill(Math.abs(value)).replace('+','')}% ${value>0?'lower':'higher'} than ${comparator}.`;
 return `${value>0?'Lower':'Higher'} ${loss} than ${comparator}.`;
}
