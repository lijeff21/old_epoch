import { useCallback, useEffect, useMemo, useState } from 'react';

import { market, MarketError, type Account } from './api/market';
import LaunchPage from '../features/home/pages/LaunchPage';
import MarketPage from '../features/market/pages/MarketPage';
import StudioPage from '../features/studio/pages/StudioPage';

export type EpochService = 'home' | 'studio' | 'market';

export default function App(){
  const [service,setService]=useState<EpochService>('home');
  const [token,setToken]=useState(()=>sessionStorage.getItem('epoch-market-token') || '');
  const [account,setAccount]=useState<Account|null>(null);
  const [accountError,setAccountError]=useState('');
  const updateToken=useCallback((value:string)=>{
    if(value) sessionStorage.setItem('epoch-market-token',value);
    else sessionStorage.removeItem('epoch-market-token');
    setAccount(null);
    setAccountError('');
    setService('home');
    setToken(value);
  },[]);
  useEffect(()=>{
    if(!token)return;
    let cancelled=false;
    const load=async()=>{
      try {
        const user=await market.me(token);
        if(!cancelled){setAccount(user);setAccountError('');}
      } catch(error){
        if(cancelled)return;
        setAccount(null);
        if(error instanceof MarketError && error.status===401){updateToken('');setAccountError('Your session expired. Please sign in again.');}
        else setAccountError('Unable to verify your account. Check that the Market service is running.');
      }
    };
    void load();
    const timer=window.setInterval(()=>void load(),5000);
    return ()=>{cancelled=true;window.clearInterval(timer);};
  },[token,updateToken]);
  const effectiveService=account && (service!=='studio' || account.role==='artist')?service:'home';
  const index=useMemo(()=>effectiveService==='studio'?1:effectiveService==='market'?2:0,[effectiveService]);

  return <div className="app-viewport">
    <div className="app-stack" style={{transform:`translateY(-${index*100}vh)`}}>
      <section className="app-section" aria-label="Home">
        <LaunchPage openStudio={()=>setService('studio')} openMarket={()=>setService('market')} token={token} account={account} accountError={accountError} setToken={updateToken}/>
      </section>
      <section className={`app-section${effectiveService==='studio'?' active':''}`} aria-label="Studio">
        {effectiveService==='studio' && <StudioPage goHome={()=>setService('home')} token={token} signOut={()=>updateToken('')}/>}
      </section>
      <section className={`app-section${effectiveService==='market'?' active':''}`} aria-label="Market">
        {effectiveService==='market' && <MarketPage goHome={()=>setService('home')} token={token} setToken={updateToken} active/>}
      </section>
    </div>
  </div>;
}
