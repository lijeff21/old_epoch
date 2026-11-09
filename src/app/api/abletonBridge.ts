export type AbletonTrackState={
  name?:string;
  volume?:number;
  mute?:number;
  solo?:number;
  arm?:number;
};

export type AbletonDeviceState={
  name?:string;
  is_active?:number|boolean|null;
};

export type AbletonBridgeState={
  ok:boolean;
  port:number;
  lastUpdateMs:number;
  live?:{tempo?:number;is_playing?:number|boolean|null};
  selected_track_index?:number|null;
  selected_track?:{name?:string};
  tracks?:AbletonTrackState[];
  devices?:AbletonDeviceState[];
};

const DEFAULT_BRIDGE_URL='http://127.0.0.1:57121';

function bridgeUrl(){
  return (import.meta as any).env?.VITE_EPOCH_ABLETON_BRIDGE_URL||DEFAULT_BRIDGE_URL;
}

export async function fetchAbletonState():Promise<AbletonBridgeState>{
  const res=await fetch(`${bridgeUrl()}/state`,{headers:{'accept':'application/json'}});
  if(!res.ok)throw new Error(`Ableton bridge error: ${res.status}`);
  return await res.json() as AbletonBridgeState;
}

export async function setTrackVolume(track_index:number,value:number){
  const res=await fetch(`${bridgeUrl()}/command`,{
    method:'POST',
    headers:{'content-type':'application/json'},
    body:JSON.stringify({type:'set_volume',track_index,value}),
  });
  if(!res.ok)throw new Error(`Bridge command failed: ${res.status}`);
}

export async function setTrackMute(track_index:number,value:boolean){
  const res=await fetch(`${bridgeUrl()}/command`,{
    method:'POST',
    headers:{'content-type':'application/json'},
    body:JSON.stringify({type:'set_mute',track_index,value}),
  });
  if(!res.ok)throw new Error(`Bridge command failed: ${res.status}`);
}

export async function setTrackSolo(track_index:number,value:boolean){
  const res=await fetch(`${bridgeUrl()}/command`,{
    method:'POST',
    headers:{'content-type':'application/json'},
    body:JSON.stringify({type:'set_solo',track_index,value}),
  });
  if(!res.ok)throw new Error(`Bridge command failed: ${res.status}`);
}

export async function setTrackArm(track_index:number,value:boolean){
  const res=await fetch(`${bridgeUrl()}/command`,{
    method:'POST',
    headers:{'content-type':'application/json'},
    body:JSON.stringify({type:'set_arm',track_index,value}),
  });
  if(!res.ok)throw new Error(`Bridge command failed: ${res.status}`);
}

export async function setDeviceActive(device_index:number,value:boolean){
  const res=await fetch(`${bridgeUrl()}/command`,{
    method:'POST',
    headers:{'content-type':'application/json'},
    body:JSON.stringify({type:'set_device_active',device_index,value}),
  });
  if(!res.ok)throw new Error(`Bridge command failed: ${res.status}`);
}

export async function selectTrack(track_index:number){
  const res=await fetch(`${bridgeUrl()}/command`,{
    method:'POST',
    headers:{'content-type':'application/json'},
    body:JSON.stringify({type:'select_track',track_index}),
  });
  if(!res.ok)throw new Error(`Bridge command failed: ${res.status}`);
}

