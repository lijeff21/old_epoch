export type VoiceIntent={label:string;match:(text:string)=>boolean;run:(text:string)=>string};
export const intents:VoiceIntent[]=[
 {label:'Create an epoch',match:t=>/^(create|add|start) (an? )?epoch\b/i.test(t),run:t=>`New epoch request: ${t.replace(/^(create|add|start) (an? )?epoch\s*/i,'').replace(/^called\s+/i,'')}`},
 {label:'Show current epoch',match:t=>/(show|open|go to).*(current )?epoch/i.test(t),run:()=> 'Showing your current chapter.'},
 {label:'Mark milestone complete',match:t=>/(complete|finish|check off).*(milestone|goal)/i.test(t),run:()=> 'Milestone voice actions are ready; choose a milestone to update.'}
];
