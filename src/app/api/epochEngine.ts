export type Stage='production'|'mixing'|'mastering';

export type GuidanceItem={
  title:string;
  why:string;
  ableton_where:string;
};

export type GuidanceEvent=
  |{type:'status';message:string}
  |{type:'guidance';pass_name:'immediate'|'refined';items:GuidanceItem[]}
  |{type:'error';message:string};

export type SongIdeaIn={
  one_liner:string;
  stage:Stage;
  vibe_words:string[];
  reference_queries:string[];
  constraints:string[];
  audio_path?:string|null;
};

export type MemoryIngestIn={
  kind?:string;
  text:string;
  metadata?:Record<string,any>;
};

export type AudioAnalysisOut={
  ok:boolean;
  error?:string|null;
  duration_s?:number|null;
  sr?:number|null;
  bpm?:number|null;
  bpm_confidence?:number|null;
  onset_density_per_s?:number|null;
  swing_ratio_p50?:number|null;
  swing_ratio_p90?:number|null;
};

export type AlsIngestOut={
  id:string;
  file_sha256:string;
  summary_text:string;
  song_graph:Record<string,any>;
};

const DEFAULT_ENGINE_URL='http://127.0.0.1:5040';

function engineUrl(){
  return (import.meta as any).env?.VITE_EPOCH_ENGINE_URL||DEFAULT_ENGINE_URL;
}

function authorization():Record<string,string>{
  const token=sessionStorage.getItem('epoch-market-token');
  return token ? {Authorization:`Bearer ${token}`} : {};
}

function parseSseChunk(chunk:string):GuidanceEvent|null{
  // Expect minimal SSE format: one or more "data: {json}" lines.
  const lines=chunk.split('\n');
  const dataLines=lines.filter(l=>l.startsWith('data:'));
  if(!dataLines.length)return null;
  const jsonText=dataLines.map(l=>l.replace(/^data:\s?/,''))
    .join('\n')
    .trim();
  if(!jsonText)return null;
  return JSON.parse(jsonText) as GuidanceEvent;
}

export async function streamGuidance(idea:SongIdeaIn,onEvent:(ev:GuidanceEvent)=>void,signal?:AbortSignal){
  const res=await fetch(`${engineUrl()}/v1/guidance/stream`,{
    method:'POST',
    headers:{'content-type':'application/json','accept':'text/event-stream',...authorization()},
    body:JSON.stringify(idea),
    signal,
  });
  if(!res.ok||!res.body)throw new Error(`Engine error: ${res.status}`);

  const reader=res.body.getReader();
  const decoder=new TextDecoder();
  let buf='';
  while(true){
    const {value,done}=await reader.read();
    if(done)break;
    buf+=decoder.decode(value,{stream:true});

    // SSE events are separated by a blank line
    while(true){
      const idx=buf.indexOf('\n\n');
      if(idx<0)break;
      const chunk=buf.slice(0,idx);
      buf=buf.slice(idx+2);
      const ev=parseSseChunk(chunk);
      if(ev)onEvent(ev);
    }
  }
}

export async function ingestMemory(payload:MemoryIngestIn){
  const res=await fetch(`${engineUrl()}/v1/memory/ingest`,{
    method:'POST',
    headers:{'content-type':'application/json',...authorization()},
    body:JSON.stringify(payload),
  });
  if(!res.ok)throw new Error(`Memory ingest failed: ${res.status}`);
  return await res.json() as {id:string};
}

export async function analyzeAudioPath(audio_path:string){
  const url=new URL(`${engineUrl()}/v1/audio/analyze`);
  url.searchParams.set('audio_path',audio_path);
  const res=await fetch(url.toString(),{headers:authorization()});
  if(!res.ok)throw new Error(`Audio analyze failed: ${res.status}`);
  return await res.json() as AudioAnalysisOut;
}

export async function ingestAlsFile(file:File){
  const form=new FormData();
  form.append('file',file);
  const res=await fetch(`${engineUrl()}/v1/als/ingest`,{
    method:'POST',
    headers:authorization(),
    body:form,
  });
  if(!res.ok)throw new Error(`ALS ingest failed: ${res.status}`);
  return await res.json() as AlsIngestOut;
}

