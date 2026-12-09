export type Fx = 'cut' | 'flash' | 'whip' | 'whipUp' | 'punch' | 'blowout' | 'fade' | 'dip';
export type Shot = {
  id: string; src: string; kind: 'video' | 'image'; from: number; to: number; start?: number; rate?: number;
  kb?: {s?: [number, number]; x?: [number, number]; y?: [number, number]; r?: [number, number]; ease?: 'inout' | 'out' | 'in' | 'linear'};
  inFx?: Fx; inDur?: number; shake?: number; grade?: string; objectPosition?: string; mirror?: boolean;
};
export type Caption = {from: number; to: number; text: string; who?: string; hi?: string[]; y?: number; size?: number; bg?: boolean};
export type Chip = {from: number; to: number; text: string; y?: number};
export type Toast = {from: number; to: number; title: string; sub: string};
export type Stamp = {from: number; to: number; times: string[]};
export type Flash = {at: number; dur: number; color: string; peak?: number};
export type Tag = {from: number; to: number; text: string};
export type Hook = {from: number; to: number; text: string; hi?: string[]; y?: number; size?: number; who?: string};
export type End = {from: number; to?: number; name: string; sub: string; price: string; offer?: string; cta: string; product: string; bg?: string; disclosure: string};
export type Theme = {key: 'hearth' | 'nova' | 'nimbus' | 'medusa'; ink: string; accent: string; accent2: string; display: string; body: string;
  mono?: string; grain: number; vignette: number};
export type AdProps = {id: string; duration: number; theme: Theme; shots: Shot[]; captions: Caption[]; chips: Chip[]; toasts?: Toast[];
  stamps?: Stamp[]; flashes?: Flash[]; tags?: Tag[]; hooks?: Hook[]; end: End; audio?: string; thumb?: {src: string; title: string; hi?: string[]; ai?: boolean; y?: number}};
