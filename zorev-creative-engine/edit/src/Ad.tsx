import React from 'react';
import {AbsoluteFill, Audio, Easing, Img, interpolate, OffthreadVideo, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import './fonts';
import type {AdProps, Caption, Chip, End, Flash, Hook, Shot, Stamp, Tag, Theme, Toast} from './types';

const FPS = 30;
const fr = (s: number) => Math.round(s * FPS);
const clamp = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};
const EMO = "'Z Emoji'";

// ------------------------------------------------------------------ shots
const ease = (k?: string) => (k === 'linear' ? (t: number) => t : k === 'out' ? Easing.out(Easing.cubic) : k === 'in' ? Easing.in(Easing.cubic) : Easing.inOut(Easing.cubic));

const ShotView: React.FC<{s: Shot}> = ({s}) => {
  const f = useCurrentFrame();
  const dur = Math.max(1, fr(s.to - s.from));
  const e = ease(s.kb?.ease)(Math.min(1, f / dur));
  const lerp = (v?: [number, number], d = 0) => (v ? v[0] + (v[1] - v[0]) * e : d);
  let sc = lerp(s.kb?.s, 1), tx = lerp(s.kb?.x), ty = lerp(s.kb?.y), blur = 0, bright = 1, op = 1;
  const rot = lerp(s.kb?.r, 0);
  const inF = Math.max(1, fr(s.inDur ?? 0.22));
  const k = Math.min(1, f / inF);
  if (f < inF) {
    if (s.inFx === 'punch') sc *= 1 + 0.14 * (1 - Easing.out(Easing.cubic)(k));
    if (s.inFx === 'whip') { tx += 1100 * (1 - Easing.out(Easing.cubic)(k)); blur = 26 * (1 - k); }
    if (s.inFx === 'whipUp') { ty += -1900 * (1 - Easing.out(Easing.cubic)(k)); blur = 26 * (1 - k); }
    if (s.inFx === 'blowout') bright = 1 + 2.2 * (1 - Easing.out(Easing.quad)(k));
    if (s.inFx === 'fade') op = k;
    if (s.inFx === 'dip') bright = 0.15 + 0.85 * k;
  }
  if (s.shake) {
    const t = f / FPS;
    tx += s.shake * (Math.sin(t * 23.1) * 0.6 + Math.sin(t * 41.7 + 1.3) * 0.4);
    ty += s.shake * (Math.sin(t * 19.3 + 2.1) * 0.6 + Math.sin(t * 37.9) * 0.4);
  }
  const style: React.CSSProperties = {width: '100%', height: '100%', objectFit: 'cover', objectPosition: s.objectPosition ?? '50% 50%'};
  const filt = `${s.grade ?? ''}${bright !== 1 ? ` brightness(${bright})` : ''}${blur > 0.5 ? ` blur(${blur.toFixed(1)}px)` : ''}`.trim();
  return (
    <AbsoluteFill style={{opacity: op, transform: `translate(${tx}px, ${ty}px) scale(${s.mirror ? -sc : sc}, ${sc}) rotate(${rot}deg)`, filter: filt || undefined}}>
      {s.kind === 'video'
        ? <OffthreadVideo src={staticFile(s.src)} startFrom={fr(s.start ?? 0)} playbackRate={s.rate ?? 1} muted style={style} />
        : <Img src={staticFile(s.src)} style={style} />}
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ shared overlays
const Grain: React.FC<{amt: number}> = ({amt}) => {
  const f = useCurrentFrame();
  if (!amt) return null;
  return <AbsoluteFill style={{opacity: amt, mixBlendMode: 'overlay', backgroundImage: `url(${staticFile(`fx/grain${f % 4}.png`)})`, backgroundSize: '540px 960px'}} />;
};
const Vignette: React.FC<{amt: number}> = ({amt}) => amt ? <AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 46%, rgba(0,0,0,0) 52%, rgba(0,0,0,${amt}) 100%)`}} /> : null;

const FlashView: React.FC<{fl: Flash}> = ({fl}) => {
  const f = useCurrentFrame(); const n = Math.max(2, fr(fl.dur));
  const o = interpolate(f, [0, 1, n], [0, fl.peak ?? 0.9, 0], clamp);
  return <AbsoluteFill style={{background: fl.color, opacity: o}} />;
};

const TagView: React.FC<{t: Tag; theme: Theme}> = ({t, theme}) => (
  <div style={{position: 'absolute', left: 126, top: 284, padding: '7px 14px', borderRadius: 10, background: 'rgba(0,0,0,0.42)',
    color: 'rgba(255,255,255,0.92)', fontFamily: "'Z Rubik'", fontWeight: 600, fontSize: 24, letterSpacing: '0.04em'}}>{t.text}</div>
);

const words = (text: string) => text.split(/(\s+)/).filter((w) => w.length);
const isHi = (w: string, hi?: string[]) => !!hi?.some((h) => w.toLowerCase().replace(/[^a-z0-9']/g, '') === h.toLowerCase());

// ------------------------------------------------------------------ HEARTH: big meme captions, warm
const HearthCap: React.FC<{c: Caption | Hook; theme: Theme}> = ({c, theme}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const ws = words(c.text); let idx = 0;
  const out = interpolate(f, [fr(c.to - c.from) - 4, fr(c.to - c.from)], [1, 0], clamp);
  return (
    <AbsoluteFill style={{alignItems: 'center', justifyContent: 'flex-start', paddingTop: c.y ?? 1010, opacity: out}}>
      <div style={{width: 820, textAlign: 'center', fontFamily: `${theme.display}, ${EMO}`, fontWeight: 800, fontSize: c.size ?? 92, lineHeight: 1.02,
        letterSpacing: '-0.02em', color: theme.ink, WebkitTextStroke: '12px rgba(28,14,6,0.92)', paintOrder: 'stroke fill',
        textShadow: '0 10px 30px rgba(0,0,0,0.35)'}}>
        {ws.map((w, i) => {
          if (/^\s+$/.test(w)) return <span key={i}>{w}</span>;
          const k = spring({frame: f - (idx++) * 3, fps, config: {damping: 11, stiffness: 220, mass: 0.6}});
          return <span key={i} style={{display: 'inline-block', transform: `scale(${0.4 + 0.6 * k})`, opacity: Math.min(1, k * 1.5),
            color: isHi(w, c.hi) ? theme.accent : theme.ink}}>{w}</span>;
        })}
      </div>
    </AbsoluteFill>
  );
};
const HearthChip: React.FC<{c: Chip; theme: Theme}> = ({c, theme}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const k = spring({frame: f, fps, config: {damping: 14, stiffness: 160}});
  const out = interpolate(f, [fr(c.to - c.from) - 5, fr(c.to - c.from)], [1, 0], clamp);
  return (
    <div style={{position: 'absolute', left: 120, top: c.y ?? 352, opacity: out, transform: `translateX(${(1 - k) * -60}px)`,
      padding: '14px 24px', borderRadius: 999, background: 'rgba(255,241,224,0.94)', color: '#2a160a', fontFamily: theme.body, fontWeight: 700,
      fontSize: 34, boxShadow: '0 12px 30px rgba(0,0,0,0.3)'}}>{c.text}</div>
  );
};

// ------------------------------------------------------------------ NOVA: diary serif, midnight
const NovaCap: React.FC<{c: Caption | Hook; theme: Theme}> = ({c, theme}) => {
  const f = useCurrentFrame();
  const ws = words(c.text); let idx = 0;
  const out = interpolate(f, [fr(c.to - c.from) - 6, fr(c.to - c.from)], [1, 0], clamp);
  return (
    <AbsoluteFill style={{alignItems: 'center', paddingTop: c.y ?? 380, opacity: out}}>
      <div style={{width: 860, textAlign: 'center', fontFamily: `${theme.display}, ${EMO}`, fontStyle: 'italic', fontSize: c.size ?? 76, lineHeight: 1.08,
        color: theme.ink, textShadow: '0 0 28px rgba(150,170,255,0.55), 0 4px 18px rgba(0,0,0,0.6)'}}>
        {ws.map((w, i) => {
          if (/^\s+$/.test(w)) return <span key={i}>{w}</span>;
          const k = interpolate(f - (idx++) * 2.5, [0, 9], [0, 1], clamp);
          return <span key={i} style={{display: 'inline-block', opacity: k, transform: `translateY(${(1 - k) * 14}px)`,
            filter: `blur(${(1 - k) * 6}px)`, color: isHi(w, c.hi) ? theme.accent : theme.ink}}>{w}</span>;
        })}
      </div>
    </AbsoluteFill>
  );
};
const NovaChip: React.FC<{c: Chip; theme: Theme}> = ({c, theme}) => {
  const f = useCurrentFrame();
  const k = interpolate(f, [0, 10], [0, 1], clamp); const out = interpolate(f, [fr(c.to - c.from) - 6, fr(c.to - c.from)], [1, 0], clamp);
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: c.y ?? 1110, textAlign: 'center', opacity: k * out}}>
      <span style={{fontFamily: theme.mono, fontSize: 30, letterSpacing: '0.22em', textTransform: 'uppercase', color: theme.accent,
        borderTop: `1px solid ${theme.accent}`, borderBottom: `1px solid ${theme.accent}`, padding: '10px 18px', background: 'rgba(4,6,22,0.55)'}}>{c.text}</span>
    </div>
  );
};
const StampView: React.FC<{s: Stamp; theme: Theme}> = ({s, theme}) => {
  const f = useCurrentFrame();
  const n = fr(s.to - s.from); const i = Math.min(s.times.length - 1, Math.floor((f / Math.max(1, n)) * s.times.length));
  return <div style={{position: 'absolute', left: 0, right: 0, top: 300, textAlign: 'center', fontFamily: theme.mono, fontSize: 40,
    letterSpacing: '0.18em', color: theme.ink, textShadow: '0 2px 12px rgba(0,0,0,0.7)'}}>{s.times[i]}</div>;
};

// ------------------------------------------------------------------ NIMBUS: whisper
const NimbusCap: React.FC<{c: Caption | Hook; theme: Theme}> = ({c, theme}) => {
  const f = useCurrentFrame(); const n = fr(c.to - c.from);
  const o = interpolate(f, [0, 10, n - 10, n], [0, 1, 1, 0], clamp);
  return (
    <AbsoluteFill style={{alignItems: 'center', paddingTop: c.y ?? 880, opacity: o}}>
      <div style={{width: 800, textAlign: 'center', fontFamily: `${theme.display}, ${EMO}`, fontWeight: 500, fontSize: c.size ?? 54, letterSpacing: '0.05em',
        color: theme.ink, textShadow: '0 2px 22px rgba(0,10,30,0.75)', textTransform: 'lowercase',
        ...('bg' in c && c.bg ? {background: 'rgba(10,26,48,0.5)', borderRadius: 40, padding: '18px 30px'} : {})}}>{c.text}</div>
    </AbsoluteFill>
  );
};
const NimbusChip: React.FC<{c: Chip; theme: Theme}> = ({c, theme}) => {
  const f = useCurrentFrame(); const n = fr(c.to - c.from);
  const o = interpolate(f, [0, 8, n - 8, n], [0, 1, 1, 0], clamp);
  return <div style={{position: 'absolute', left: 0, right: 0, top: c.y ?? 1150, textAlign: 'center', opacity: o}}>
    <span style={{fontFamily: theme.body, fontWeight: 600, fontSize: 32, letterSpacing: '0.12em', color: '#F2F8FF', textTransform: 'lowercase',
      background: 'rgba(18,42,72,0.62)', padding: '12px 26px', borderRadius: 999, boxShadow: '0 8px 30px rgba(0,20,50,0.25)'}}>{c.text}</span></div>;
};

// ------------------------------------------------------------------ MEDUSA: game HUD + documentary subtitles
const MedusaCap: React.FC<{c: Caption | Hook; theme: Theme}> = ({c, theme}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const k = spring({frame: f, fps, config: {damping: 15, stiffness: 200}}); const n = fr(c.to - c.from);
  const out = interpolate(f, [n - 4, n], [1, 0], clamp);
  return (
    <AbsoluteFill style={{alignItems: 'center', paddingTop: c.y ?? 1040, opacity: out}}>
      <div style={{maxWidth: 840, textAlign: 'center', transform: `translateY(${(1 - k) * 30}px)`, opacity: k}}>
        {c.who ? <div style={{fontFamily: "'Z Bungee'", fontSize: 26, color: theme.accent2, letterSpacing: '0.12em', marginBottom: 8}}>{c.who}</div> : null}
        <span style={{fontFamily: `${theme.body}, ${EMO}`, fontWeight: 800, fontSize: c.size ?? 64, lineHeight: 1.12, color: '#fff',
          background: 'rgba(14,8,28,0.62)', boxDecorationBreak: 'clone', WebkitBoxDecorationBreak: 'clone', padding: '4px 18px', borderRadius: 14}}>
          {words(c.text).map((w, i) => <span key={i} style={{color: isHi(w, c.hi) ? theme.accent : '#fff'}}>{w}</span>)}
        </span>
      </div>
    </AbsoluteFill>
  );
};
const MedusaChip: React.FC<{c: Chip; theme: Theme}> = ({c, theme}) => {
  const f = useCurrentFrame(); const n = fr(c.to - c.from);
  const k = interpolate(f, [0, 6], [0, 1], clamp); const out = interpolate(f, [n - 5, n], [1, 0], clamp);
  return <div style={{position: 'absolute', left: 120, top: c.y ?? 330, opacity: k * out, fontFamily: "'Z DMMono'", fontSize: 28, color: theme.ink,
    background: 'rgba(10,6,22,0.7)', border: `2px solid ${theme.accent}`, padding: '10px 16px', borderRadius: 10}}>
    <span style={{color: theme.accent}}>▸ </span>{c.text}</div>;
};
const ToastView: React.FC<{t: Toast; theme: Theme}> = ({t, theme}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig(); const n = fr(t.to - t.from);
  const k = spring({frame: f, fps, config: {damping: 13, stiffness: 180}}); const out = interpolate(f, [n - 6, n], [0, 1], clamp);
  return (
    <div style={{position: 'absolute', left: 140, right: 140, top: 300, transform: `translateY(${(1 - k) * -160 - out * 160}px)`, opacity: 1 - out,
      display: 'flex', alignItems: 'center', gap: 22, padding: '20px 26px', borderRadius: 26, background: 'rgba(16,10,30,0.88)',
      border: `2px solid ${theme.accent2}`, boxShadow: `0 0 40px ${theme.accent2}66`}}>
      <div style={{width: 78, height: 78, borderRadius: 999, background: `radial-gradient(circle at 35% 30%, ${theme.accent}, ${theme.accent2})`,
        display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 44, fontFamily: EMO}}>🏆</div>
      <div>
        <div style={{fontFamily: "'Z Bungee'", fontSize: 30, color: theme.accent, letterSpacing: '0.06em'}}>{t.title}</div>
        <div style={{fontFamily: theme.body, fontWeight: 700, fontSize: 32, color: '#fff'}}>{t.sub}</div>
      </div>
    </div>
  );
};

const CapFor: Record<string, React.FC<{c: Caption | Hook; theme: Theme}>> = {hearth: HearthCap, nova: NovaCap, nimbus: NimbusCap, medusa: MedusaCap};
const ChipFor: Record<string, React.FC<{c: Chip; theme: Theme}>> = {hearth: HearthChip, nova: NovaChip, nimbus: NimbusChip, medusa: MedusaChip};

// ------------------------------------------------------------------ end cards (one per personality, ~2.5 s)
const EndCard: React.FC<{e: End; theme: Theme}> = ({e, theme}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const k = spring({frame: f, fps, config: {damping: 16, stiffness: 140}});
  const k2 = spring({frame: f - 5, fps, config: {damping: 16, stiffness: 140}});
  const k3 = spring({frame: f - 10, fps, config: {damping: 16, stiffness: 140}});
  const key = theme.key;
  const bg = e.bg ? <Img src={staticFile(e.bg)} style={{width: '100%', height: '100%', objectFit: 'cover'}} /> : null;
  const product = <Img src={staticFile(e.product)} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920,
    transform: `scale(${0.94 + 0.06 * k})`, transformOrigin: '50% 45%', opacity: k}} />;
  const disclosure = <div style={{position: 'absolute', left: 120, right: 120, top: 1206, textAlign: 'center', fontFamily: "'Z Rubik'", fontWeight: 500,
    fontSize: 25, color: key === 'nimbus' ? 'rgba(20,40,70,0.85)' : 'rgba(255,255,255,0.82)'}}>{e.disclosure}</div>;
  if (key === 'hearth') return (
    <AbsoluteFill style={{background: '#f3e6d4'}}>{bg}{product}
      <div style={{position: 'absolute', left: 120, right: 120, top: 860, transform: `translateY(${(1 - k2) * 40}px)`, opacity: k2, textAlign: 'center'}}>
        <div style={{fontFamily: theme.display, fontWeight: 800, fontSize: 104, color: '#2a160a', letterSpacing: '-0.03em', lineHeight: 0.95}}>{e.name}</div>
        <div style={{fontFamily: theme.body, fontWeight: 600, fontSize: 36, color: '#5b3a22', marginTop: 10}}>{e.sub}</div>
      </div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 1060, textAlign: 'center', opacity: k3, transform: `scale(${0.9 + 0.1 * k3})`}}>
        <span style={{fontFamily: theme.display, fontWeight: 800, fontSize: 52, color: '#2a160a'}}>{e.price}</span>
        <span style={{display: 'inline-block', marginLeft: 22, padding: '14px 30px', borderRadius: 999, background: '#e8742a', color: '#fff8ef',
          fontFamily: theme.body, fontWeight: 800, fontSize: 36, verticalAlign: 'middle'}}>{e.cta}</span>
        {e.offer ? <div style={{fontFamily: theme.body, fontWeight: 600, fontSize: 28, color: '#5b3a22', marginTop: 14}}>{e.offer}</div> : null}
      </div>
      <div style={{position: 'absolute', left: 120, right: 120, top: 1206, textAlign: 'center', fontFamily: "'Z Rubik'", fontWeight: 500, fontSize: 25,
        color: 'rgba(42,22,10,0.75)'}}>{e.disclosure}</div>
    </AbsoluteFill>
  );
  if (key === 'nova') return (
    <AbsoluteFill>{bg}{product}
      <div style={{position: 'absolute', left: 0, right: 0, top: 830, textAlign: 'center', opacity: k2, transform: `translateY(${(1 - k2) * 24}px)`}}>
        <div style={{fontFamily: theme.mono, fontSize: 30, letterSpacing: '0.4em', color: theme.accent}}>ZOREV</div>
        <div style={{fontFamily: theme.display, fontStyle: 'italic', fontSize: 120, color: theme.ink, lineHeight: 1}}>{e.name}</div>
        <div style={{fontFamily: theme.display, fontSize: 40, color: theme.ink, opacity: 0.85}}>{e.sub}</div>
      </div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 1072, textAlign: 'center', opacity: k3}}>
        <span style={{fontFamily: theme.mono, fontSize: 40, color: theme.accent, letterSpacing: '0.08em'}}>{e.price}</span>
        <span style={{fontFamily: theme.mono, fontSize: 34, color: theme.ink, marginLeft: 26, letterSpacing: '0.12em'}}>{e.cta}</span>
        {e.offer ? <div style={{fontFamily: theme.mono, fontSize: 24, color: theme.ink, opacity: 0.8, marginTop: 14, letterSpacing: '0.08em'}}>{e.offer}</div> : null}
      </div>
      {disclosure}
    </AbsoluteFill>
  );
  if (key === 'nimbus') return (
    <AbsoluteFill style={{background: '#eaf2fb'}}>{bg}{product}
      <div style={{position: 'absolute', left: 0, right: 0, top: 900, textAlign: 'center', opacity: k2}}>
        <div style={{fontFamily: theme.display, fontWeight: 600, fontSize: 86, color: '#16324f', letterSpacing: '0.04em', textTransform: 'lowercase'}}>{e.name}</div>
        <div style={{fontFamily: theme.body, fontWeight: 500, fontSize: 34, color: '#3a5a7c', letterSpacing: '0.08em'}}>{e.sub}</div>
      </div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 1078, textAlign: 'center', opacity: k3, fontFamily: theme.body, fontWeight: 700, fontSize: 38, color: '#16324f'}}>
        {e.price} <span style={{fontWeight: 500, opacity: 0.8}}>· {e.cta}</span>
        {e.offer ? <div style={{fontWeight: 500, fontSize: 26, opacity: 0.8, marginTop: 10}}>{e.offer}</div> : null}
      </div>
      {disclosure}
    </AbsoluteFill>
  );
  // medusa: loot-drop card
  const glow = 0.6 + 0.4 * Math.sin(f / 5);
  return (
    <AbsoluteFill style={{background: '#0b0716'}}>{bg}{product}
      <div style={{position: 'absolute', left: 0, right: 0, top: 812, textAlign: 'center', opacity: k2}}>
        <span style={{fontFamily: "'Z Bungee'", fontSize: 30, color: '#0b0716', background: theme.accent, padding: '6px 18px', borderRadius: 8,
          boxShadow: `0 0 ${30 * glow}px ${theme.accent}`}}>NEW DESK RESIDENT</span>
        <div style={{fontFamily: "'Z Bungee'", fontSize: 108, color: '#fff', marginTop: 18, textShadow: `0 0 30px ${theme.accent2}`}}>{e.name}</div>
        <div style={{fontFamily: theme.body, fontWeight: 700, fontSize: 36, color: theme.ink}}>{e.sub}</div>
      </div>
      <div style={{position: 'absolute', left: 0, right: 0, top: 1090, textAlign: 'center', opacity: k3}}>
        <span style={{fontFamily: "'Z Bungee'", fontSize: 50, color: theme.accent}}>{e.price}</span>
        <span style={{fontFamily: theme.body, fontWeight: 800, fontSize: 34, color: '#fff', marginLeft: 22}}>{e.cta}</span>
        {e.offer ? <div style={{fontFamily: theme.body, fontWeight: 700, fontSize: 28, color: theme.accent2, marginTop: 10}}>{e.offer}</div> : null}
      </div>
      {disclosure}
    </AbsoluteFill>
  );
};

// an end card with a 'to' hands back to the opening shot (seamless loop): it fades out over its last 8 frames
const EndFade: React.FC<{e: End; children: React.ReactNode}> = ({e, children}) => {
  const f = useCurrentFrame();
  const n = e.to ? fr(e.to - e.from) : 0;
  const o = e.to ? interpolate(f, [n - 8, n], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}) : 1;
  // a slow push-in keeps the CTA hold alive (no frozen frames) without pulling focus
  return <AbsoluteFill style={{opacity: o, transform: `scale(${1 + 0.0004 * f})`, transformOrigin: '50% 44%'}}>{children}</AbsoluteFill>;
};

// ------------------------------------------------------------------ the ad
export const Ad: React.FC<AdProps> = (p) => {
  const Cap = CapFor[p.theme.key]; const ChipV = ChipFor[p.theme.key];
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {p.shots.map((s) => (
        <Sequence key={s.id} from={fr(s.from)} durationInFrames={Math.max(1, fr(s.to) - fr(s.from))}><ShotView s={s} /></Sequence>
      ))}
      <Vignette amt={p.theme.vignette} />
      <Grain amt={p.theme.grain} />
      {(p.flashes ?? []).map((fl, i) => <Sequence key={`fl${i}`} from={fr(fl.at)} durationInFrames={Math.max(2, fr(fl.dur))}><FlashView fl={fl} /></Sequence>)}
      {(p.hooks ?? []).map((h, i) => <Sequence key={`h${i}`} from={fr(h.from)} durationInFrames={fr(h.to - h.from)}><Cap c={h} theme={p.theme} /></Sequence>)}
      {p.captions.map((c, i) => <Sequence key={`c${i}`} from={fr(c.from)} durationInFrames={fr(c.to - c.from)}><Cap c={c} theme={p.theme} /></Sequence>)}
      {p.chips.map((c, i) => <Sequence key={`k${i}`} from={fr(c.from)} durationInFrames={fr(c.to - c.from)}><ChipV c={c} theme={p.theme} /></Sequence>)}
      {(p.stamps ?? []).map((s, i) => <Sequence key={`s${i}`} from={fr(s.from)} durationInFrames={fr(s.to - s.from)}><StampView s={s} theme={p.theme} /></Sequence>)}
      {(p.toasts ?? []).map((t, i) => <Sequence key={`t${i}`} from={fr(t.from)} durationInFrames={fr(t.to - t.from)}><ToastView t={t} theme={p.theme} /></Sequence>)}
      {(p.tags ?? []).map((t, i) => <Sequence key={`g${i}`} from={fr(t.from)} durationInFrames={fr(t.to - t.from)}><TagView t={t} theme={p.theme} /></Sequence>)}
      <Sequence from={fr(p.end.from)} durationInFrames={p.end.to ? fr(p.end.to - p.end.from) : undefined}>
        <EndFade e={p.end}><EndCard e={p.end} theme={p.theme} /></EndFade>
      </Sequence>
      {p.audio ? <Audio src={staticFile(p.audio)} /> : null}
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ thumbnail (first-frame quality cover)
export const Thumb: React.FC<AdProps> = (p) => {
  const t = p.thumb!;
  const Cap = CapFor[p.theme.key];
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Img src={staticFile(t.src)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      <Vignette amt={p.theme.vignette} />
      <Cap c={{from: 0, to: 10, text: t.title, hi: t.hi, y: t.y ?? 420}} theme={p.theme} />
      {t.ai ? <TagView t={{from: 0, to: 10, text: 'AI-generated person'}} theme={p.theme} /> : null}
    </AbsoluteFill>
  );
};
