import { X } from 'lucide-react';
import { useEffect, useRef, useState, type FormEvent } from 'react';
import { createPortal } from 'react-dom';
import { market, type Account } from '../../../app/api/market';
import Leaderboard from '../../market/components/Leaderboard';

type Props = {openStudio:()=>void;openMarket:()=>void;token:string;account:Account|null;accountError:string;setToken:(token:string)=>void};

export default function LaunchPage({openStudio,openMarket,token,account,accountError,setToken}:Props){
  const [signup,setSignup]=useState(true);
  const [username,setUsername]=useState('');
  const [password,setPassword]=useState('');
  const [role,setRole]=useState<'artist'|'fan'>('fan');
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  const [notice,setNotice]=useState('');
  const [accountOpen,setAccountOpen]=useState(false);
  const artworkRef=useRef<HTMLDivElement>(null);
  const accountRef=useRef<HTMLElement>(null);
  const accountButtonRef=useRef<HTMLButtonElement|null>(null);

  useEffect(()=>{
    const scroller=document.querySelector<HTMLElement>('.app-section[aria-label="Home"]');
    if(!scroller)return;
    let frame=0;
    const updateArtwork=()=>{
      cancelAnimationFrame(frame);
      frame=requestAnimationFrame(()=>{
        const range=Math.max(1,scroller.scrollHeight-scroller.clientHeight);
        const progress=Math.max(0,Math.min(1,scroller.scrollTop/range));
        const artwork=artworkRef.current;
        artwork?.style.setProperty('--character-turn',`${(-progress*28).toFixed(2)}deg`);
        artwork?.style.setProperty('--character-slide',`${(progress*4).toFixed(2)}vw`);
        artwork?.style.setProperty('--character-squeeze',`${(1-progress*.12).toFixed(3)}`);
        artwork?.style.setProperty('--string-pull',`${(progress*5).toFixed(2)}vw`);
        artwork?.style.setProperty('--string-sweep',`${(progress*4).toFixed(2)}vh`);
        artwork?.style.setProperty('--string-rotation',`${(progress*8).toFixed(2)}deg`);
      });
    };
    scroller.addEventListener('scroll',updateArtwork,{passive:true});
    updateArtwork();
    return ()=>{scroller.removeEventListener('scroll',updateArtwork);cancelAnimationFrame(frame);};
  },[]);

  useEffect(()=>{
    if(!accountOpen)return;
    accountRef.current?.querySelector<HTMLElement>('button, input')?.focus();
    const handleKey=(event:KeyboardEvent)=>{
      if(event.key==='Escape'){setAccountOpen(false);accountButtonRef.current?.focus();}
      if(event.key==='Tab'){
        const elements=accountRef.current?.querySelectorAll<HTMLElement>('button:not(:disabled), input:not(:disabled), [href], [tabindex]:not([tabindex="-1"])');
        if(!elements?.length)return;
        const first=elements[0],last=elements[elements.length-1];
        if(event.shiftKey && document.activeElement===first){event.preventDefault();last.focus();}
        else if(!event.shiftKey && document.activeElement===last){event.preventDefault();first.focus();}
      }
    };
    document.addEventListener('keydown',handleKey);
    return ()=>document.removeEventListener('keydown',handleKey);
  },[accountOpen]);
  const authenticate=async(event:FormEvent)=>{
    event.preventDefault();
    setBusy(true);setError('');setNotice('');
    let registered=false;
    try {
      if(signup){await market.register(username,password,role);registered=true;}
      const result=await market.login(username,password);
      setToken(result.access_token);
      setPassword('');
      setNotice(signup?'Account created and signed in.':'Signed in.');
      setAccountOpen(false);
      accountButtonRef.current?.focus();
    } catch(e:unknown) {
      if(registered) setSignup(false);
      setError(`${registered?'Account created, but sign-in failed. Please sign in. ':''}${e instanceof Error?e.message:'Authentication failed'}`);
    } finally {setBusy(false);}
  };
  const signOut=async()=>{
    setBusy(true);setError('');setNotice('');
    try {
      await market.logout(token);
      setToken('');setNotice('Signed out.');
    } catch(e:unknown) {setError(e instanceof Error?e.message:'Sign-out failed');}
    finally {setBusy(false);}
  };
  return <div className="launch-shell">
    <div className="launch-artwork" ref={artworkRef} aria-hidden="true">
      <img className="launch-artwork-base" src="/epoch-art-backdrop.png" alt=""/>
      <img className="launch-line-layer launch-line-silhouette" src="/epoch-art-silhouette.png" alt=""/>
      <img className="launch-line-layer launch-strings-left" src="/epoch-art-strings-left.png" alt=""/>
      <img className="launch-line-layer launch-strings-right" src="/epoch-art-strings-right.png" alt=""/>
    </div>
    {accountOpen&&createPortal(<div className="account-backdrop" onClick={event=>{if(event.target===event.currentTarget){setAccountOpen(false);accountButtonRef.current?.focus();}}}>
      <section ref={accountRef} className="launch-account" id="launch-account-panel" role="dialog" aria-modal="true" aria-labelledby="account-heading">
        <button className="account-close" type="button" aria-label="Close account dialog" onClick={()=>{setAccountOpen(false);accountButtonRef.current?.focus();}}><X size={18}/></button>
        {token ? <div className="launch-account-signed"><h2 id="account-heading">Your account</h2><span>{account ? `Signed in as ${account.username} · ${account.role==='artist'?'Artist':'Fan'}` : 'Checking your account…'}</span><button className="secondary-btn" disabled={busy} onClick={()=>void signOut()}>Sign out</button></div> :
          <form className="market-form" onSubmit={event=>void authenticate(event)}>
            <h2 id="account-heading">{signup?'Create your account':'Sign in to your account'}</h2>
            <p>Sign in to access Market. Studio is available to artists.</p>
            {signup&&<fieldset className="market-role" disabled={busy}>
              <legend>I’m joining as</legend>
              <div className="role-options">
                <label className={`role-option${role==='artist'?' selected':''}`}><input type="radio" name="role" value="artist" checked={role==='artist'} onChange={()=>setRole('artist')}/><span><b>Artist</b><small>Create and share your music</small></span></label>
                <label className={`role-option${role==='fan'?' selected':''}`}><input type="radio" name="role" value="fan" checked={role==='fan'} onChange={()=>setRole('fan')}/><span><b>Fan / user</b><small>Discover and support artists</small></span></label>
              </div>
            </fieldset>}
            <label>Username<input value={username} onChange={e=>setUsername(e.target.value)} required minLength={3} maxLength={32} pattern="[a-zA-Z0-9_]+" autoComplete="username"/></label>
            <label>Password<input type="password" value={password} onChange={e=>setPassword(e.target.value)} required minLength={10} maxLength={128} autoComplete={signup?'new-password':'current-password'}/></label>
            <div className="market-actions"><button className="primary-btn" disabled={busy}>{signup?'Create account':'Sign in'}</button><button type="button" className="secondary-btn" disabled={busy} onClick={()=>{setSignup(!signup);setError('');setNotice('');}}>{signup?'Already have an account?':'Create account instead'}</button></div>
          </form>}
        {(error||accountError)&&<div className="market-message error" role="alert">{error||accountError}</div>}
        {notice&&<div className="market-message" role="status">{notice}</div>}
      </section>
    </div>,document.body)}

    <main className="launch-main">
      <div className="launch-center">
        <section className="launch-hero" aria-label="Epoch home">
          <div className="launch-brand">
            <img className="launch-logo" src="/epoch-mark.png" alt="Epoch wing emblem"/>
            <div className="launch-word">EPOCH</div>
          </div>
          <div className="launch-actions" aria-label="Epoch workspaces">
            <button ref={accountButtonRef} className="launch-btn studio-btn" onClick={event=>{if(account?.role==='artist')openStudio();else{accountButtonRef.current=event.currentTarget;setAccountOpen(true);setError(token?'Your account is still being verified.':'Sign in with an artist account to enter Studio.');}}}>Studio</button>
            <button className="launch-btn market-btn" onClick={event=>{if(account)openMarket();else{accountButtonRef.current=event.currentTarget;setAccountOpen(true);setError(token?'Your account is still being verified.':'Sign in required to enter Market.');}}}>Market</button>
          </div>
        </section>
        <Leaderboard/>
      </div>
    </main>
  </div>;
}
