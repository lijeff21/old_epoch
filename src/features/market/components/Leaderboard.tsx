import { useEffect, useState } from 'react';
import { market, type Leaderboard, type MarketTrends, type TrendPeriod } from '../../../app/api/market';
import { MarketTrend, TrendPeriodSelector, useMarketTrends } from './MarketTrend';

const money=(cents:number)=>'$'+(cents/100).toFixed(2);
type LeaderboardRow = {id:string;name:string;detail:string;value:number};

function Ranking({title,rows,empty,trends,kind}:{title:string;rows:LeaderboardRow[];empty:string;trends:MarketTrends|null;kind:'songs'|'artists'}){
  const maximum=Math.max(0,...rows.map(row=>row.value));
  return <div className="leader-card">
    <div className="leader-card-heading"><h3>{title}</h3><span>TOP 10</span></div>
    {rows.length ? <ol className="leader-list">
      {rows.map((row,index)=><li className="leader-row" key={row.id}>
        <span className="leader-rank">{String(index+1).padStart(2,'0')}</span>
        <div className="leader-entry"><div className="leader-entry-text"><span className="leader-title">{row.name}</span><span className="leader-sub">{row.detail}</span></div>
          <div className="leader-bar" aria-hidden="true"><span style={{width:`${maximum ? row.value/maximum*100 : 0}%`}}/></div>
        </div>
        <span className="leader-money">{money(row.value)}</span>
        <div className="leader-trend"><MarketTrend points={kind==='songs'?trends?.songs[row.id]?.backing:trends?.artists[row.id]} start={trends?.start ?? 0} end={trends?.end ?? 0} label="Virtual backing"/></div>
      </li>)}
    </ol> : <p className="leader-empty">{empty}</p>}
  </div>;
}

export default function Leaderboard({id='leaderboard-heading'}:{id?:string}){
  const [leaderboard,setLeaderboard]=useState<Leaderboard | null>(null);
  const [error,setError]=useState('');
  const [period,setPeriod]=useState<TrendPeriod>('day');
  const trends=useMarketTrends(period);
  useEffect(()=>{
    let cancelled=false;
    let sequence=0;
    const refresh=async()=>{
      const request=++sequence;
      try {
        const data=await market.leaderboard();
        if(!cancelled && request===sequence){setLeaderboard(data);setError('');}
      } catch {
        if(!cancelled && request===sequence){setLeaderboard(null);setError('Leaderboard unavailable. Start the Market service to see the rankings.');}
      }
    };
    void refresh();
    const unsubscribe=market.subscribe(()=>void refresh());
    return ()=>{cancelled=true;unsubscribe();};
  },[]);
  return <section className="launch-leaderboard" aria-labelledby={id}>
    <div className="leader-header">
      <div className="leader-eyebrow"><span/> THE EPOCH LEADERBOARD</div>
      <h2 id={id}>The next era is taking shape.</h2>
      <p>Discover the songs gaining support and the artists building momentum. Find your place in the movement.</p>
    </div>
    <div className="leader-meta"><span>TOP 10 · CURRENT VIRTUAL BACKING</span><span>SIMULATED MARKET</span></div>
    <TrendPeriodSelector period={period} onChange={setPeriod}/>
    {error && <div className="leader-status" role="status">{error}</div>}
    {!leaderboard && !error && <div className="leader-status" role="status">Loading rankings…</div>}
    {leaderboard && <div className="leader-grid">
      <Ranking title="Songs on the rise" empty="No songs listed yet." kind="songs" trends={trends} rows={leaderboard.songs.map(song=>({id:song.id,name:song.title,detail:`by ${song.artist}`,value:song.investment_cents}))}/>
      <Ranking title="Artists to watch" empty="No artists listed yet." kind="artists" trends={trends} rows={leaderboard.artists.map(artist=>({id:artist.id,name:artist.username,detail:`${artist.songs_listed} ${artist.songs_listed===1?'song':'songs'} listed`,value:artist.investment_cents}))}/>
    </div>}
    <p className="leader-footnote">Ranked by the current simulated value of shares held; figures are not real investments. Charts show recorded history and update live when connected.</p>
  </section>;
}
