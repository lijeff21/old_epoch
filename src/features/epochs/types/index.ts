export type Milestone = { id: string; title: string; date: string; done: boolean };
export type Epoch = { id: string; title: string; intention: string; start: string; end: string; color: string; milestones: Milestone[] };
