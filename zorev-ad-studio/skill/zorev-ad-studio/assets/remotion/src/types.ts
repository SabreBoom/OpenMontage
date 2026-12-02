// The props one ad is rendered from: written by scripts/build_ad.py from scripts/specs/<id>.json.
// All times are seconds on the ad's own timeline (30 fps, 1080x1920).

export type Grade = {
  sat?: number; // saturate(), 1 = as shot
  bright?: number; // brightness()
  contrast?: number;
  hue?: number; // hue-rotate degrees
  sepia?: number;
  blur?: number; // px
  tint?: string; // colour laid over the shot
  tintOpacity?: number;
  tintBlend?: "multiply" | "screen" | "overlay" | "soft-light" | "color";
};

export type Layer = { src: string; start: number; focusY?: number; grade?: Grade };

export type ShotSpec = {
  kind: "video" | "image" | "black" | "stack";
  src?: string; // path under public/
  start?: number; // seconds into the media (video)
  layers?: Layer[]; // stack: horizontal bands, top to bottom
  from: number;
  to: number;
  zoom?: [number, number]; // scale at the start and end of the shot
  focus?: [number, number]; // transform origin, 0..1
  pan?: [number, number, number, number]; // translate x0, y0 -> x1, y1 (px)
  grade?: Grade;
  gradeFrom?: Grade; // the shot opens on this grade and eases to `grade`
  gradeRamp?: number; // seconds
  fadeIn?: number;
  fadeOut?: number;
  rate?: number;
};

export type CapWord = { w: string; a: number; b: number };
export type CapGroup = { a: number; b: number; words: CapWord[]; y: number };

export type TextSpec = {
  type: "hook" | "chip" | "super" | "list";
  text: string;
  from: number;
  to: number;
  y?: number;
  size?: number;
  items?: { text: string; at: number }[]; // list: lines that land one by one
};

export type FxSpec = {
  type: "flash" | "leak" | "glitch" | "punch" | "dark";
  at: number;
  dur: number;
  color?: string;
  strength?: number;
};

export type EndCardSpec = {
  from: number;
  name: string;
  tagline: string;
  price: string;
  shipping?: string;
  offer?: string;
  url: string;
  image: string;
  imageFocus?: [number, number];
};

export type AdProps = {
  id: string;
  duration: number;
  accent: string;
  accent2: string;
  glow: string;
  shots: ShotSpec[];
  captions: CapGroup[];
  texts: TextSpec[];
  fx: FxSpec[];
  endcard: EndCardSpec;
  audio?: string;
  disclosure?: string;
  grain?: number;
  vignette?: number;
};
