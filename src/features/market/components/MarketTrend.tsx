import { useEffect, useState } from 'react';
import { market, type MarketTrends, type TrendPeriod, type TrendPoint } from '../../../app/api/market';

export function useMarketTrends(period:TrendPeriod){
  const [data,setData]=useState<MarketTrends|null>(null);
  useEffect(()=>{
    let cancelled=false;
    let sequence=0;
    setData(null);
    const refresh=async()=>{
      const request=++sequence;
      try {
        const result=await market.trends(period);
        if(!cancelled && request===sequence)setData(result);
      } catch {
        if(!cancelled && request===sequence)setData(null);
      }
    };
    void refresh();
    const unsubscribe=market.subscribe(()=>void refresh());
    return ()=>{cancelled=true;unsubscribe();};
  },[period]);
  return data;
}

export function TrendPeriodSelector({period,onChange}:{period:TrendPeriod;onChange:(period:TrendPeriod)=>void}){
  return <div className="trend-period" role="group" aria-label="Chart time period">
    {([['day','1D'],['week','1W'],['month','1M']] as const).map(([value,label])=><button type="button" key={value} aria-pressed={period===value} className={period===value?'selected':''} onClick={()=>onChange(value)}>{label}</button>)}
  </div>;
}

export function MarketTrend({points,start,end,label}:{points:TrendPoint[]|undefined;start:number;end:number;label:string}){
  if(!points?.length)return <div className="trend-empty">No recorded history for this period.</div>;
  const values=points.map(point=>point.value);
  const min=Math.min(...values),max=Math.max(...values);
  const range=Math.max(max-min,1);
  const x=(time:number)=>Math.max(0,Math.min(100,(time-start)/Math.max(end-start,1)*100));
  const y=(value:number)=>max===min?25:44-(value-min)/range*38;
  const last=points[points.length-1];
  const line=[...points,{time:end,value:last.value}].map(point=>`${x(point.time)},${y(point.value)}`).join(' ');
  return <div className="trend-chart">
    <div className="trend-label"><span>{label}</span><span>${(last.value/100).toFixed(2)}</span></div>
    <svg viewBox="0 0 100 50" preserveAspectRatio="none" role="img" aria-label={`${label}, latest $${(last.value/100).toFixed(2)}. ${points.length} recorded points.`}>
      <path d="M0 25 H100 M0 49 H100" className="trend-grid"/>
      <polyline points={line} className="trend-line" vectorEffect="non-scaling-stroke"/>
    </svg>
    <div className="trend-axis"><span>{new Date(Math.max(start,points[0].time)).toLocaleDateString()}</span><span>Now</span></div>
  </div>;
}
