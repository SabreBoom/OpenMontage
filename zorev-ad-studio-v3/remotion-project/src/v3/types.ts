// ZOREV V3 props (one schema, four visual identities chosen by theme.key)
export type ThemeKey = "hearth" | "nova" | "nimbus" | "medusa";

export type Theme = {
  key: ThemeKey;
  ink: string; // main text colour
  dim: string; // secondary text colour
  accent: string;
  accent2: string;
  panel: string; // caption / chip panel colour (rgba)
  display: string; // CSS font stack for hooks + end card name
  body: string; // CSS font stack for captions
  mono?: string;
  grain: number; // 0..1 film grain opacity
  vignette: number; // 0..1
  scrim: string; // top/bottom legibility scrim colour (rgba)
  price?: string; // end-card price colour (defaults to accent)
  ctaInk?: string; // CTA label colour (defaults to near-black)
  capTop?: number; // caption block top (px)
};

export type Layer = {
  src: string;
  z?: [number, number]; // scale over the shot
  d?: [number, number, number, number]; // drift x0,y0 -> x1,y1 (px)
  origin?: [number, number]; // transform origin (px on the 1080x1920 canvas)
  opacity?: number;
  blend?: "normal" | "screen" | "multiply" | "soft-light" | "lighten";
  focus?: [number, number]; // object-position (%), full-frame layers only
};

export type Shot = {
  id: string;
  kind: "video" | "image" | "layers" | "color";
  from: number;
  to: number;
  src?: string;
  start?: number; // seconds into the prepared clip
  rate?: number;
  zoom?: [number, number];
  focus?: number[]; // [x,y] or [x0,y0,x1,y1] object-position in %
  rot?: [number, number];
  origin?: [number, number]; // transform origin for zoom (px)
  grade?: string; // CSS filter
  gradeTo?: string; // optional second grade, crossfaded over the shot
  color?: string;
  layers?: Layer[];
  inFx?: "cut" | "fade" | "dip" | "zoom" | "wipe" | "rise";
  inDur?: number;
  outFx?: "cut" | "fade" | "dip";
  outDur?: number;
  tint?: string;
  tintOp?: number;
};

export type Caption = { from: number; to: number; text: string; who: "N" | "A" | "B"; hi?: string[] };
export type Hook = { from: number; to: number; text: string; hi?: string[]; sub?: string; y?: number; panel?: boolean };
export type Chip = { from: number; to: number; text: string; y?: number };
export type Flash = { at: number; color?: string; dur?: number; amt?: number };

export type End = {
  from: number;
  bg: string;
  product: string;
  productW: number;
  productBottom?: number;
  full?: boolean; // product is a full-canvas layer (shadow already in bg); scale around anchorY
  anchorY?: number;
  name: string;
  sub: string;
  price: string;
  cta: string;
  disclosure?: string;
};

export type V3Props = {
  id: string;
  duration: number;
  theme: Theme;
  shots: Shot[];
  captions: Caption[];
  hooks: Hook[];
  chips: Chip[];
  flashes: Flash[];
  end: End;
  audio?: string;
  tag?: { from: number; to: number; text: string };
  safeOverlay?: boolean;
  watermark?: string;
};
