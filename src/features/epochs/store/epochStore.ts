import { create } from 'zustand';
import type { Epoch } from '../types';
const today = new Date();
const plus = (n: number) => { const d = new Date(today); d.setDate(d.getDate() + n); return d.toISOString().slice(0,10); };
const initial: Epoch[] = [{id:'current',title:'Build with intention',intention:'Create consistent momentum on the work that matters.',start:plus(-12),end:plus(78),color:'#a694ff',milestones:[{id:'m1',title:'Define the direction',date:plus(-5),done:true},{id:'m2',title:'Ship the first version',date:plus(14),done:false},{id:'m3',title:'Review what is working',date:plus(40),done:false}]},{id:'next',title:'A little more room',intention:'Protect time for learning, rest, and good ideas.',start:plus(79),end:plus(169),color:'#ff927e',milestones:[{id:'m4',title:'Choose a learning project',date:plus(90),done:false}]}];
type Store = { epochs: Epoch[]; addEpoch: (title:string,intention:string,start:string,end:string)=>void; toggleMilestone:(epochId:string,milestoneId:string)=>void; addMilestone:(epochId:string,title:string,date:string)=>void; removeEpoch:(id:string)=>void };
export const useEpochStore = create<Store>((set)=>({epochs:JSON.parse(localStorage.getItem('epoch-data')||'null')||initial,
 addEpoch:(title,intention,start,end)=>set(s=>({epochs:[...s.epochs,{id:crypto.randomUUID(),title,intention,start,end,color:'#77d6bb',milestones:[]}]})),
 toggleMilestone:(eid,mid)=>set(s=>({epochs:s.epochs.map(e=>e.id===eid?{...e,milestones:e.milestones.map(m=>m.id===mid?{...m,done:!m.done}:m)}:e)})),
 addMilestone:(eid,title,date)=>set(s=>({epochs:s.epochs.map(e=>e.id===eid?{...e,milestones:[...e.milestones,{id:crypto.randomUUID(),title,date,done:false}]}:e)})),
 removeEpoch:(id)=>set(s=>({epochs:s.epochs.filter(e=>e.id!==id)})),
}));
useEpochStore.subscribe(s=>localStorage.setItem('epoch-data',JSON.stringify(s.epochs)));
