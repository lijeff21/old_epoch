import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Activity, CircleHelp, Compass, TrendingUp, Trophy } from 'lucide-react';
import { market, MarketError, type Account, type Song, type TrendPeriod } from '../../../app/api/market';
import Leaderboard from '../components/Leaderboard';
import { MarketTrend, TrendPeriodSelector, useMarketTrends } from '../components/MarketTrend';

const money = (cents: number) => `$${(cents / 100).toFixed(2)}`;
const nav = [['Exchange', TrendingUp], ['Leaderboard', Trophy], ['Portfolio', Activity], ['List a song', Compass]] as const;
type Page = typeof nav[number][0];

type Props = {goHome:()=>void;token:string;setToken:(token:string)=>void;active:boolean};

export default function MarketPage({goHome,token,setToken,active}:Props) {
  if(!token){
    return <div className="epoch-shell">
      <main className="studio" id="top"><header className="topbar"><div className="crumb"><b>Market</b><span>/</span><span>Locked</span></div><div className="top-tools"><button className="top-home" onClick={goHome}>Home</button></div></header>
        <div className="page-wrap"><div className="market-card"><h2>Sign in required</h2><p>You must sign in on the Home page before using Market.</p><button className="secondary-btn" onClick={goHome}>Go to Home</button></div></div>
      </main>
    </div>;
  }

  const [page, setPage] = useState<Page>('Exchange');
  const [songs, setSongs] = useState<Song[]>([]);
  const [account, setAccount] = useState<Account | null>(null);
  const [title, setTitle] = useState('');
  const [amount, setAmount] = useState('');
  const [purpose, setPurpose] = useState('');
  const [quantities, setQuantities] = useState<Record<string, number>>({});
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const [period, setPeriod] = useState<TrendPeriod>('day');
  const trends = useMarketTrends(period);

  const refresh = useCallback(async () => {
    const [list, user] = await Promise.all([market.songs(), token ? market.me(token) : Promise.resolve(null)]);
    setSongs(list);
    setAccount(user);
  }, [token]);

  useEffect(() => {
    let cancelled = false;
    let sequence = 0;
    setAccount(null);
    if (!active) return;
    const update = async () => {
      const request = ++sequence;
      try {
        const [list, user] = await Promise.all([market.songs(), token ? market.me(token) : Promise.resolve(null)]);
        if (!cancelled && request === sequence) {setSongs(list);setAccount(user);}
      } catch (e: unknown) {
        if (cancelled || request !== sequence) return;
        if (e instanceof MarketError && e.status === 401) {
          setToken(''); setAccount(null);
          setError('Your session expired. Return home to sign in again.');
        } else setError(e instanceof Error ? e.message : 'Unable to load market');
      }
    };
    void update();
    const unsubscribe = market.subscribe(() => void update());
    return () => { cancelled = true; unsubscribe(); };
  }, [active, token, setToken]);

  const run = async (action: () => Promise<void>) => {
    setBusy(true); setError(''); setNotice('');
    try { await action(); }
    catch (e: unknown) { setError(e instanceof Error ? e.message : 'Market request failed'); }
    finally { setBusy(false); }
  };
  const signOut = () => void run(async () => {
    await market.logout(token);
    setToken(''); setAccount(null); setNotice('Signed out.');
  });
  const transact = (song: Song, side: 'buy' | 'sell') => {
    const quantity = quantities[song.id] ?? 1;
    if (!Number.isInteger(quantity) || quantity < 1 || quantity > 10000) return;
    void run(async () => {
      const quote = await market.quote(token, song.id, side, quantity);
      if (!window.confirm(`${side === 'buy' ? 'Buy' : 'Sell'} ${quantity} ${quantity === 1 ? 'share' : 'shares'} of ${song.title} for ${money(quote.total_cents)} in virtual funds? Indicative price after trade: ${money(quote.new_price_cents)}.`)) return;
      const result = await market.trade(token, song.id, side, quantity, quote);
      if (side === 'buy') setQuantities(current => ({...current, [song.id]: 0}));
      setNotice(`${side === 'buy' ? 'Bought' : 'Sold'} shares. New price: ${money(result.new_price_cents)}.`);
      await refresh();
    });
  };
  const issue = (event: FormEvent) => {
    event.preventDefault();
    void run(async () => {
      await market.issue(token, title);
      await refresh(); setTitle(''); setPage('Exchange'); setNotice('Song listed.');
    });
  };
  const credit = (kind: 'borrow' | 'repay') => void run(async () => {
    const cents = Math.round(Number(amount) * 100);
    if (kind === 'borrow') {
      if (!window.confirm(`Borrow ${money(cents)} in virtual funds? A ${money(Math.ceil(cents / 20))} fee will be added to your virtual debt.`)) return;
      await market.borrow(token, cents, purpose);
      setPurpose('');
    } else await market.repay(token, cents);
    await refresh(); setAmount(''); setNotice(kind === 'borrow' ? 'Virtual funds borrowed.' : 'Virtual debt repaid.');
  });

  return <div className="epoch-shell">
    <aside className="side-rail">
      <a className="logo" href="#top"><img className="logo-symbol" src="/epoch-mark.png" alt="Epoch wing emblem"/><span>EPOCH</span></a>
      <div className="artist-card"><div className="avatar">{account?.username.slice(0, 2).toUpperCase() || 'M'}</div><div><b>{account?.username || 'Loading…'}</b><small>{account?.role==='artist'?'Artist account':account?.role==='fan'?'Fan account':'Market simulation'}</small></div></div>
      <div className="rail-caption">MARKET</div>
      <nav className="rail-nav">{nav.filter(([label]) => label !== 'List a song' || account?.role === 'artist').map(([label, Icon]) => <button key={label} className={page === label ? 'selected' : ''} onClick={() => setPage(label)}><Icon size={17}/><span>{label}</span></button>)}</nav>
      <div className="rail-bottom"><div className="plan-box"><b>Simulation only</b><span>No real money, securities, payments, or withdrawals.</span></div><div className="help-link"><CircleHelp size={15}/> Local preview</div></div>
    </aside>
    <main className="studio" id="top">
      <header className="topbar"><div className="crumb"><b>Market</b><span>/</span><span>{page}</span></div><div className="top-tools"><button className="top-home" onClick={goHome}>Home</button>{token && <button className="top-home" disabled={busy} onClick={signOut}>Sign out</button>}</div></header>
      <div className="page-wrap market-exchange">
        <div className="page-heading"><div className="kicker">VIRTUAL MARKET · NO REAL MONEY</div><h1>{page}</h1>{page==='Exchange' && account && <div className="market-motto">{account.role==='artist'?'See the dollar sign beside the number.':'Be the reason behind greatness'}</div>}<p>Explore a simulated song exchange. Prices are illustrative and do not represent real ownership or financial value.</p></div>
        {error && <div className="market-message error" role="alert">{error}</div>}
        {notice && <div className="market-message" role="status">{notice}</div>}
        {page === 'Leaderboard' && <div className="market-leaderboard"><Leaderboard id="market-leaderboard-heading"/></div>}
        {!token && <div className="market-card"><p>Create an account or sign in on the landing page to trade and list songs.</p><button className="secondary-btn" onClick={goHome}>Go to account</button></div>}
        {page === 'Exchange' && <><div className="market-card"><h2>Song listings</h2><p>Simulated prices follow public share supply, not real buyer and seller orders. Larger trades move the price more; review the total and price impact before confirming. Prices update live when connected.</p><TrendPeriodSelector period={period} onChange={setPeriod}/></div>
          <div className="market-list">{songs.map(song => {
            const change = song.price_cents - song.previous_price_cents;
            const owned = account?.holdings.find(h => h.song_id === song.id)?.quantity || 0;
            const quantity = quantities[song.id] ?? 1;
            const invalidQuantity = !Number.isInteger(quantity) || quantity < 1 || quantity > 10000;
            return <div className="market-card" key={song.id}>
              <div className="market-song-heading"><div><h2>{song.title}</h2><p>by {song.artist} · {song.available_shares} of {song.total_shares / 2} public shares available · {song.total_shares / 2} reserved · {owned} owned</p></div><div><strong>{money(song.price_cents)}</strong><div className={change < 0 ? 'price-down' : 'price-up'}>{change > 0 ? '+' : ''}{money(change)} last trade</div></div></div>
              <p>Song valuation: {money(song.price_cents * song.total_shares)}</p>
              <MarketTrend points={trends?.songs[song.id]?.price} start={trends?.start ?? 0} end={trends?.end ?? 0} label="Share price"/>
              {account && <div className="market-actions"><label>Shares<input type="number" min="0" max="10000" step="1" value={quantity} onChange={e => setQuantities(current => ({...current, [song.id]: Number(e.target.value)}))}/></label><button className="primary-btn" disabled={busy || invalidQuantity} onClick={() => transact(song, 'buy')}>Buy</button><button className="secondary-btn" disabled={busy || invalidQuantity || !owned} onClick={() => transact(song, 'sell')}>Sell</button></div>}
            </div>;
          })}{!songs.length && <div className="market-card">No songs listed yet.</div>}</div></>}
        {page === 'Portfolio' && (account ? <div className="market-list">
          <div className="market-grid"><div className="market-card"><h2>Virtual balance</h2><strong>{money(account.balance_cents)}</strong></div>{account.role === 'artist' && account.funding_estimate && <><div className="market-card"><h2>Estimated artist momentum</h2><strong>{money(account.funding_estimate.estimate_cents)}</strong><p>Illustrative score, not a financial valuation: catalog {money(account.funding_estimate.catalog_cents)}, supporters {money(account.funding_estimate.supporters_cents)}, backing {money(account.funding_estimate.backing_cents)}, recent activity {money(account.funding_estimate.activity_cents)}.</p></div><div className="market-card"><h2>Outstanding virtual debt</h2><strong>{money(account.debt_cents)}</strong></div><div className="market-card"><h2>Available virtual credit</h2><strong>{money(account.available_credit_cents)}</strong><p>20% of the estimate less outstanding debt, allowing for the 5% fee. Not a real loan offer or risk assessment.</p></div></>}</div>
          {account.role === 'artist' && <div className="market-card market-form"><h2>Virtual borrowing</h2><p>A 5% fee is added to virtual debt. Funding requests, evidence review, real payments, and default-related share transfers are not available.</p><label>Intended use (for example, marketing or distribution)<input type="text" minLength={10} maxLength={500} value={purpose} onChange={e => setPurpose(e.target.value)}/></label><label>Amount in virtual dollars<input type="number" min="0.01" step="0.01" value={amount} onChange={e => setAmount(e.target.value)}/></label><div className="market-actions"><button className="primary-btn" disabled={busy || !amount || purpose.trim().length < 10} onClick={() => credit('borrow')}>Borrow</button><button className="secondary-btn" disabled={busy || !amount} onClick={() => credit('repay')}>Repay</button></div></div>}
          <div className="market-card"><h2>Holdings</h2>{account.holdings.length ? account.holdings.map(h => <p key={h.song_id}>{h.title}: {h.quantity} shares · {money(h.price_cents * h.quantity)}</p>) : <p>No shares owned yet.</p>}</div>
        </div> : <div className="market-card">{token ? 'Loading your portfolio…' : 'Sign in on the landing page to view your portfolio.'}</div>)}
        {page === 'List a song' && (account?.role === 'artist' ? <form className="market-card market-form" onSubmit={issue}><h2>List a song</h2><p>Each song starts with 10,000 simulated shares at $0.10 each, for a $1,000 initial valuation. Half are offered to the public; the other half are reserved. Listing does not establish legal ownership or rights.</p><label>Song title<input required maxLength={100} value={title} onChange={e => setTitle(e.target.value)}/></label><button className="primary-btn" disabled={busy}>List song</button></form> : <div className="market-card">{account ? 'Listing is available to artists.' : 'Loading your account…'}</div>)}
      </div>
    </main>
  </div>;
}
