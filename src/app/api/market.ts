export type Song = {
  id: string; artist_id: string; artist: string; title: string;
  total_shares: number; available_shares: number; price_cents: number; previous_price_cents: number;
};

export type Account = {
  id: string; username: string; role: 'artist' | 'fan'; balance_cents: number; debt_cents: number;
  credit_limit_cents: number; available_credit_cents: number;
  funding_estimate: {estimate_cents:number; catalog_cents:number; supporters_cents:number; backing_cents:number; activity_cents:number; supporters:number; recent_shares_traded:number} | null;
  holdings: { song_id: string; title: string; quantity: number; price_cents: number }[];
};

export type LeaderboardSong = {
  id: string; title: string; artist: string;
  price_cents: number; total_shares: number; investment_cents: number;
};

export type LeaderboardArtist = {
  id: string; username: string; investment_cents: number; songs_listed: number;
};

export type Leaderboard = {songs: LeaderboardSong[]; artists: LeaderboardArtist[]};
export type TrendPeriod = 'day' | 'week' | 'month';
export type TrendPoint = {time:number; value:number};
export type MarketTrends = {start:number; end:number; songs:Record<string,{price:TrendPoint[];backing:TrendPoint[]}>; artists:Record<string,TrendPoint[]>};
export type TradeQuote = {total_cents:number; new_price_cents:number; available_shares:number; price_cents:number};

const marketUrl = import.meta.env.VITE_EPOCH_MARKET_URL || 'http://127.0.0.1:5050';
const listeners = new Set<()=>void>();
let stream:EventSource|undefined;
let fallback:number|undefined;

function notifyListeners(){listeners.forEach(listener=>listener());}
function subscribe(refresh:()=>void){
  listeners.add(refresh);
  if(!stream){
    stream=new EventSource(`${marketUrl}/v1/exchange/events`);
    stream.onmessage=()=>{if(fallback !== undefined){window.clearInterval(fallback);fallback=undefined;}notifyListeners();};
    stream.onerror=()=>{if(fallback === undefined)fallback=window.setInterval(notifyListeners,5000);};
  }
  return ()=>{
    listeners.delete(refresh);
    if(!listeners.size){stream?.close();stream=undefined;if(fallback !== undefined){window.clearInterval(fallback);fallback=undefined;}}
  };
}

export class MarketError extends Error {
  constructor(message: string, public status: number) { super(message); }
}

async function request<T>(path: string, token?: string, body?: object): Promise<T> {
  const response = await fetch(`${marketUrl}/v1/exchange${path}`, {
    method: body === undefined ? 'GET' : 'POST',
    headers: {
      ...(body === undefined ? {} : { 'Content-Type': 'application/json' }),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
  });
  if (!response.ok) {
    const data: { detail?: string | object } = await response.json();
    throw new MarketError(typeof data.detail === 'string' ? data.detail : `Market request failed (${response.status})`, response.status);
  }
  return response.json() as Promise<T>;
}

export const market = {
  register: (username: string, password: string, role: 'fan'|'artist' = 'fan') =>
    request<{message: string}>('/register', undefined, {username, password, role}),
  login: (username: string, password: string) => request<{access_token: string}>('/login', undefined, {username, password}),
  logout: (token: string) => request<{message: string}>('/logout', token, {}),
  songs: () => request<Song[]>('/songs'),
  leaderboard: () => request<Leaderboard>('/leaderboard'),
  trends: (period:TrendPeriod) => request<MarketTrends>(`/trends?period=${period}`),
  subscribe,
  me: (token: string) => request<Account>('/me', token),
  issue: (token: string, title: string) =>
    request<{id: string}>('/songs', token, {title}),
  quote: (token:string, id:string, side:'buy'|'sell', quantity:number) =>
    request<TradeQuote>(`/songs/${encodeURIComponent(id)}/quote`, token, {side, quantity}),
  trade: (token: string, id: string, side: 'buy' | 'sell', quantity: number, quote: TradeQuote) =>
    request<{new_price_cents: number}>(`/songs/${encodeURIComponent(id)}/trades`, token, {side, quantity, expected_price_cents:quote.price_cents, expected_available_shares:quote.available_shares, expected_total_cents:quote.total_cents}),
  borrow: (token: string, amount_cents: number, purpose:string) => request<{message: string;fee_cents:number}>('/borrow', token, {amount_cents, purpose}),
  repay: (token: string, amount_cents: number) => request<{message: string}>('/repay', token, {amount_cents}),
};

