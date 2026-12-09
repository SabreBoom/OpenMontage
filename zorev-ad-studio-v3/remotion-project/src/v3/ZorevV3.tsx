import React from "react";
import {
  AbsoluteFill,
  Easing,
  Html5Audio,
  Img,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { Caption, Chip, End, Hook, Layer, Shot, Theme, V3Props } from "./types";
import "./fontsV3";

const FPS = 30;
const fr = (s: number) => Math.round(s * FPS);
const clamp = { extrapolateLeft: "clamp" as const, extrapolateRight: "clamp" as const };
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
const ease = Easing.bezier(0.33, 0, 0.2, 1);

// ------------------------------------------------------------------ shots
const LayerView: React.FC<{ L: Layer; p: number }> = ({ L, p }) => {
  const z = L.z ? lerp(L.z[0], L.z[1], ease(p)) : 1;
  const d = L.d ?? [0, 0, 0, 0];
  const dx = lerp(d[0], d[2], ease(p));
  const dy = lerp(d[1], d[3], ease(p));
  const o = L.origin ?? [540, 960];
  return (
    <Img
      src={staticFile(L.src)}
      style={{
        position: "absolute",
        inset: 0,
        width: "100%",
        height: "100%",
        objectFit: "cover",
        objectPosition: L.focus ? `${L.focus[0]}% ${L.focus[1]}%` : "50% 50%",
        transformOrigin: `${o[0]}px ${o[1]}px`,
        transform: `translate(${dx}px, ${dy}px) scale(${z})`,
        opacity: L.opacity ?? 1,
        mixBlendMode: L.blend ?? "normal",
      }}
    />
  );
};

const ShotView: React.FC<{ s: Shot }> = ({ s }) => {
  const f = useCurrentFrame();
  const dur = Math.max(1, fr(s.to - s.from));
  const p = Math.min(1, Math.max(0, f / dur));
  const ep = ease(p);
  const z = s.zoom ? lerp(s.zoom[0], s.zoom[1], ep) : 1;
  const r = s.rot ? lerp(s.rot[0], s.rot[1], ep) : 0;
  let fx = 50;
  let fy = 50;
  if (s.focus && s.focus.length >= 2) {
    fx = s.focus.length >= 4 ? lerp(s.focus[0], s.focus[2], ep) : s.focus[0];
    fy = s.focus.length >= 4 ? lerp(s.focus[1], s.focus[3], ep) : s.focus[1];
  }
  const inD = Math.max(1, fr(s.inDur ?? 0.3));
  const outD = Math.max(1, fr(s.outDur ?? 0.3));
  let opacity = 1;
  let inScale = 1;
  let inY = 0;
  let clip: string | undefined;
  let dip = 0;
  if (s.inFx === "fade") opacity = interpolate(f, [0, inD], [0, 1], clamp);
  if (s.inFx === "dip") dip = interpolate(f, [0, inD], [1, 0], clamp);
  if (s.inFx === "zoom") {
    inScale = interpolate(f, [0, inD], [1.14, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
    opacity = interpolate(f, [0, Math.max(1, inD * 0.5)], [0, 1], clamp);
  }
  if (s.inFx === "rise") {
    inY = interpolate(f, [0, inD], [140, 0], { ...clamp, easing: Easing.out(Easing.cubic) });
    opacity = interpolate(f, [0, Math.max(1, inD * 0.6)], [0, 1], clamp);
  }
  if (s.inFx === "wipe") {
    const k = interpolate(f, [0, inD], [100, 0], { ...clamp, easing: Easing.inOut(Easing.cubic) });
    clip = `inset(${k}% 0 0 0)`;
  }
  if (s.outFx === "fade") opacity *= interpolate(f, [dur - outD, dur], [1, 0], clamp);
  if (s.outFx === "dip") dip = Math.max(dip, interpolate(f, [dur - outD, dur], [0, 1], clamp));

  const o = s.origin ?? [540, 960];
  const camera: React.CSSProperties = {
    position: "absolute",
    inset: 0,
    transformOrigin: `${o[0]}px ${o[1]}px`,
    transform: `translateY(${inY}px) scale(${z * inScale}) rotate(${r}deg)`,
  };
  const fill: React.CSSProperties = {
    position: "absolute",
    inset: 0,
    width: "100%",
    height: "100%",
    objectFit: "cover",
    objectPosition: `${fx}% ${fy}%`,
  };
  let media: React.ReactNode = null;
  if (s.kind === "video") {
    media = (
      <OffthreadVideo
        src={staticFile(s.src!)}
        trimBefore={Math.round((s.start ?? 0) * FPS)}
        muted
        playbackRate={s.rate ?? 1}
        style={fill}
        transparent={false}
      />
    );
  } else if (s.kind === "image") {
    media = <Img src={staticFile(s.src!)} style={fill} />;
  } else if (s.kind === "layers") {
    media = (s.layers ?? []).map((L, i) => <LayerView key={i} L={L} p={p} />);
  } else {
    media = <AbsoluteFill style={{ backgroundColor: s.color ?? "#000" }} />;
  }
  const gradeK = s.gradeTo ? ep : 0;
  return (
    <AbsoluteFill style={{ opacity, clipPath: clip, overflow: "hidden", backgroundColor: "#000" }}>
      <div style={{ ...camera, filter: s.grade, opacity: s.gradeTo ? 1 - gradeK : 1 }}>{media}</div>
      {s.gradeTo ? <div style={{ ...camera, filter: s.gradeTo, opacity: gradeK }}>{media}</div> : null}
      {s.tint ? <AbsoluteFill style={{ backgroundColor: s.tint, opacity: s.tintOp ?? 0.2, mixBlendMode: "soft-light" }} /> : null}
      {dip > 0 ? <AbsoluteFill style={{ backgroundColor: "#000", opacity: dip }} /> : null}
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ text helpers
const fadeIO = (t: number, a: number, b: number, inS = 0.18, outS = 0.18) =>
  Math.min(interpolate(t, [a, a + inS], [0, 1], clamp), interpolate(t, [b - outS, b], [1, 0], clamp));

const Words: React.FC<{ text: string; hi?: string[]; hiColor: string; reveal?: (i: number) => number }> = ({
  text,
  hi,
  hiColor,
  reveal,
}) => {
  const parts = text.split(" ");
  return (
    <>
      {parts.map((w, i) => {
        const clean = w.replace(/[^\p{L}\p{N}'’]/gu, "").toLowerCase();
        const isHi = (hi ?? []).some((h) => h.toLowerCase() === clean);
        const k = reveal ? reveal(i) : 1;
        return (
          <span key={i} style={{ color: isHi ? hiColor : undefined, opacity: 0.18 + 0.82 * k, display: "inline" }}>
            {w}
            {i < parts.length - 1 ? " " : ""}
          </span>
        );
      })}
    </>
  );
};

// ------------------------------------------------------------------ captions (one style per identity)
const CaptionLayer: React.FC<{ caps: Caption[]; theme: Theme; t: number }> = ({ caps, theme, t }) => {
  if (theme.key === "nova") return <Bubbles caps={caps} theme={theme} t={t} />;
  const c = caps.find((c) => t >= c.from && t < c.to);
  if (!c) return null;
  const o = fadeIO(t, c.from, c.to, 0.12, 0.16);
  const k = Math.min(1, (t - c.from) / 0.22);
  const words = c.text.split(" ").length;
  const span = Math.max(0.25, Math.min((c.to - c.from) * 0.6, words * 0.28));
  const reveal = (i: number) => interpolate(t, [c.from + (span * i) / words, c.from + (span * i) / words + 0.14], [0, 1], clamp);

  if (theme.key === "hearth") {
    return (
      <div
        style={{
          position: "absolute",
          left: 120,
          right: 120,
          top: 1020,
          textAlign: "center",
          fontFamily: theme.body,
          fontStyle: "italic",
          fontWeight: 520,
          fontSize: 66,
          lineHeight: 1.1,
          letterSpacing: "-0.01em",
          color: theme.ink,
          opacity: o,
          transform: `translateY(${(1 - Easing.out(Easing.cubic)(k)) * 16}px)`,
          textShadow: "0 2px 22px rgba(20,10,4,0.75), 0 1px 3px rgba(0,0,0,0.6)",
          fontVariationSettings: '"opsz" 72, "SOFT" 60',
        }}
      >
        <Words text={c.text} hi={c.hi} hiColor={theme.accent} reveal={reveal} />
      </div>
    );
  }
  if (theme.key === "nimbus") {
    const dot = c.who === "A" ? theme.accent : c.who === "B" ? theme.accent2 : "transparent";
    return (
      <div
        style={{
          position: "absolute",
          left: 120,
          right: 120,
          top: 1040,
          display: "flex",
          justifyContent: "center",
          opacity: o,
          transform: `translateY(${(1 - Easing.out(Easing.cubic)(k)) * 12}px)`,
        }}
      >
        <div
          style={{
            fontFamily: theme.body,
            fontWeight: c.who === "N" ? 600 : 800,
            fontSize: 58,
            lineHeight: 1.15,
            color: c.who === "N" ? theme.dim : theme.ink,
            textAlign: "center",
            textShadow: "0 0 26px rgba(120,170,255,0.45), 0 2px 10px rgba(0,0,0,0.65)",
          }}
        >
          {c.who !== "N" ? (
            <span
              style={{
                display: "inline-block",
                width: 18,
                height: 18,
                borderRadius: 9,
                background: dot,
                marginRight: 18,
                transform: "translateY(-6px)",
                boxShadow: `0 0 16px ${dot}`,
              }}
            />
          ) : null}
          <Words text={c.text} hi={c.hi} hiColor={theme.accent} reveal={reveal} />
        </div>
      </div>
    );
  }
  // medusa: terminal card with speaker label + typewriter
  const label = c.who === "A" ? "ME" : c.who === "B" ? "FRIEND" : "";
  const chars = c.text.length;
  const typeDur = Math.min((c.to - c.from) * 0.65, chars * 0.045);
  const shown = Math.floor(interpolate(t, [c.from, c.from + typeDur], [0, chars], clamp));
  const typing = shown < chars;
  const blink = Math.floor(t * 2.4) % 2 === 0;
  return (
    <div style={{ position: "absolute", left: 120, right: 120, top: theme.capTop ?? 1040, opacity: o }}>
      <div
        style={{
          background: theme.panel,
          border: `1.5px solid ${theme.accent}55`,
          borderRadius: 22,
          padding: "22px 30px 26px",
          boxShadow: `0 0 40px ${theme.accent}22`,
          transform: `translateY(${(1 - Easing.out(Easing.cubic)(k)) * 14}px)`,
        }}
      >
        {label ? (
          <div
            style={{
              fontFamily: theme.mono,
              fontSize: 26,
              letterSpacing: "0.22em",
              color: c.who === "A" ? theme.accent : theme.accent2,
              marginBottom: 8,
            }}
          >
            {label}
          </div>
        ) : null}
        <div style={{ fontFamily: theme.body, fontWeight: 600, fontSize: 52, lineHeight: 1.16, color: theme.ink, minHeight: 60 }}>
          {c.text.slice(0, shown)}
          <span
            style={{
              display: "inline-block",
              width: 22,
              height: 46,
              marginLeft: 6,
              transform: "translateY(8px)",
              background: theme.accent,
              opacity: typing || blink ? 0.9 : 0,
            }}
          />
        </div>
      </div>
    </div>
  );
};

const Bubbles: React.FC<{ caps: Caption[]; theme: Theme; t: number }> = ({ caps, theme, t }) => {
  // the current bubble plus the one before it (if recent), like a chat thread
  const idx = caps.map((c, i) => (t >= c.from ? i : -1)).filter((i) => i >= 0);
  if (!idx.length) return null;
  const cur = idx[idx.length - 1];
  const c = caps[cur];
  if (t > c.to + 0.05) return null;
  const list = [cur];
  if (cur > 0 && c.from - caps[cur - 1].to < 1.6 && t - caps[cur - 1].from < 4.5) list.unshift(cur - 1);
  const lineCount = (s: string) => Math.max(1, Math.ceil((s.length * 25) / 600));
  const H = (s: string) => lineCount(s) * 60 + 48;
  let bottom = 1232;
  const els: React.ReactNode[] = [];
  for (let j = list.length - 1; j >= 0; j--) {
    const b = caps[list[j]];
    const h = H(b.text);
    const top = bottom - h;
    const k = spring({ frame: fr(t - b.from), fps: FPS, config: { damping: 14, stiffness: 190, mass: 0.6 } });
    const isA = b.who === "A";
    const o = Math.min(interpolate(t, [b.from, b.from + 0.08], [0, 1], clamp), interpolate(t, [c.to - 0.15, c.to], [1, 0], clamp));
    els.push(
      <div
        key={list[j]}
        style={{
          position: "absolute",
          top,
          left: isA ? 120 : undefined,
          right: isA ? undefined : 120,
          maxWidth: 680,
          opacity: o * (j < list.length - 1 ? 0.55 : 1),
          transformOrigin: isA ? "0% 100%" : "100% 100%",
          transform: `scale(${0.6 + 0.4 * k})`,
        }}
      >
        <div
          style={{
            fontFamily: theme.body,
            fontWeight: 600,
            fontSize: 48,
            lineHeight: 1.25,
            padding: "22px 32px",
            borderRadius: 38,
            borderBottomLeftRadius: isA ? 10 : 38,
            borderBottomRightRadius: isA ? 38 : 10,
            color: isA ? "#ffffff" : "#141634",
            background: isA ? `linear-gradient(135deg, ${theme.accent}, ${theme.accent2})` : "rgba(244,242,255,0.96)",
            boxShadow: isA ? `0 10px 40px ${theme.accent}55` : "0 10px 30px rgba(0,0,0,0.35)",
          }}
        >
          {b.text}
        </div>
      </div>,
    );
    bottom = top - 18;
  }
  return <>{els}</>;
};

// ------------------------------------------------------------------ hooks + chips
export const HookView: React.FC<{ h: Hook; theme: Theme; t: number }> = ({ h, theme, t }) => {
  const f = fr(t - h.from);
  const o = h.from <= 0.001 ? interpolate(t, [h.to - 0.2, h.to], [1, 0], clamp) : fadeIO(t, h.from, h.to, 0.1, 0.2);
  const settle = interpolate(f, [0, 7], [1.045, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  const base: React.CSSProperties = {
    position: "absolute",
    left: 120,
    right: 120,
    top: h.y ?? 330,
    textAlign: "center",
    opacity: o,
    transform: `scale(${settle})`,
    transformOrigin: "50% 0%",
  };
  const panel: React.CSSProperties = h.panel
    ? { display: "inline-block", padding: "18px 30px 22px", borderRadius: 30, background: theme.panel, boxShadow: "0 10px 40px rgba(0,0,0,0.35)" }
    : {};
  if (theme.key === "hearth")
    return (
      <div style={base}>
        <div
          style={{
            fontFamily: theme.display,
            fontWeight: 800,
            fontSize: 80,
            lineHeight: 1.02,
            letterSpacing: "-0.02em",
            color: theme.ink,
            textShadow: "0 3px 26px rgba(0,0,0,0.7)",
            fontVariationSettings: '"opsz" 144, "SOFT" 30, "WONK" 1',
          }}
        >
          <Words text={h.text} hi={h.hi} hiColor={theme.accent} />
        </div>
      </div>
    );
  if (theme.key === "nova")
    return (
      <div style={base}>
        <div
          style={{
            fontFamily: theme.display,
            fontWeight: 700,
            fontSize: 78,
            lineHeight: 1.04,
            letterSpacing: "-0.01em",
            color: theme.ink,
            textTransform: "uppercase",
            textShadow: "0 4px 30px rgba(10,6,40,0.85)",
          }}
        >
          <Words text={h.text} hi={h.hi} hiColor={theme.accent2} />
        </div>
        <div
          style={{
            margin: "22px auto 0",
            height: 6,
            borderRadius: 3,
            width: interpolate(f, [2, 14], [0, 300], { ...clamp, easing: Easing.out(Easing.cubic) }),
            background: `linear-gradient(90deg, ${theme.accent}, ${theme.accent2})`,
          }}
        />
      </div>
    );
  if (theme.key === "nimbus") {
    const words = h.text.split(" ");
    return (
      <div style={base}>
        <div
          style={{
            ...panel,
            fontFamily: theme.display,
            fontWeight: 900,
            fontSize: 84,
            lineHeight: 1.03,
            color: theme.ink,
            textShadow: "0 0 34px rgba(130,180,255,0.55), 0 3px 16px rgba(0,0,0,0.6)",
          }}
        >
          {words.map((w, i) => {
            const d = h.from <= 0.001 ? 0 : i * 2;
            const y = interpolate(f - d, [0, 8], [i === 0 || h.from <= 0.001 ? 0 : -30, 0], { ...clamp, easing: Easing.out(Easing.back(1.6)) });
            return (
              <span key={i} style={{ display: "inline-block", transform: `translateY(${y}px)`, marginRight: i < words.length - 1 ? 22 : 0 }}>
                {w}
              </span>
            );
          })}
        </div>
      </div>
    );
  }
  return (
    <div style={base}>
      <div
        style={{
          fontFamily: theme.display,
          fontWeight: 800,
          fontSize: 88,
          lineHeight: 1.02,
          letterSpacing: "-0.02em",
          color: theme.ink,
          textShadow: `0 0 30px ${theme.accent}55, 0 3px 14px rgba(0,0,0,0.7)`,
        }}
      >
        <Words text={h.text} hi={h.hi} hiColor={theme.accent} />
      </div>
      {h.sub ? (
        <div
          style={{
            display: "inline-block",
            marginTop: 20,
            padding: "10px 22px",
            borderRadius: 12,
            background: "rgba(8,8,14,0.72)",
            border: `1.5px solid ${theme.accent}88`,
            fontFamily: theme.mono,
            fontWeight: 600,
            fontSize: 34,
            letterSpacing: "0.08em",
            color: "#ffffff",
            opacity: interpolate(t, [h.from + 0.45, h.from + 0.6], [0, 1], clamp),
          }}
        >
          {h.sub}
        </div>
      ) : null}
    </div>
  );
};

const ChipView: React.FC<{ c: Chip; theme: Theme; t: number }> = ({ c, theme, t }) => {
  const o = fadeIO(t, c.from, c.to, 0.2, 0.25);
  const k = interpolate(t, [c.from, c.from + 0.35], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  const mono = theme.key === "medusa";
  return (
    <div style={{ position: "absolute", left: 120, top: c.y ?? 350, opacity: o, transform: `translateX(${(1 - k) * -24}px)` }}>
      <div
        style={{
          display: "inline-flex",
          alignItems: "center",
          gap: 16,
          padding: "16px 26px",
          borderRadius: theme.key === "medusa" ? 14 : 40,
          background: theme.panel,
          border: `1.5px solid ${theme.accent}66`,
          fontFamily: mono ? theme.mono : theme.body,
          fontWeight: mono ? 500 : 700,
          fontSize: mono ? 30 : 34,
          letterSpacing: mono ? "0.04em" : "0",
          color: theme.ink,
          boxShadow: "0 8px 30px rgba(0,0,0,0.35)",
        }}
      >
        <span style={{ width: 12, height: 12, borderRadius: 6, background: theme.accent, boxShadow: `0 0 12px ${theme.accent}` }} />
        {c.text}
      </div>
    </div>
  );
};

// ------------------------------------------------------------------ end card (shared structure, themed)
const EndCard: React.FC<{ e: End; theme: Theme; dur: number }> = ({ e, theme, dur }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const bgIn = interpolate(f, [0, 10], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  const rise = (d: number) => spring({ frame: f - d, fps, config: { damping: 18, stiffness: 130, mass: 0.8 } });
  const zoom = interpolate(f, [0, dur * fps], [1.06, 1.0]);
  const pk = rise(2);
  const bottom = e.productBottom ?? 860;
  const out = interpolate(t, [dur - 0.35, dur], [1, 0.0], clamp);
  return (
    <AbsoluteFill style={{ opacity: bgIn }}>
      <AbsoluteFill style={{ transform: `scale(${zoom})` }}>
        <Img src={staticFile(e.bg)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      </AbsoluteFill>
      <AbsoluteFill style={{ opacity: out }}>
        <div
          style={{
            position: "absolute",
            top: 292,
            left: 120,
            right: 120,
            textAlign: "center",
            fontFamily: "'V3 Sora'",
            fontWeight: 600,
            fontSize: 30,
            letterSpacing: "0.55em",
            color: theme.ink,
            opacity: 0.85 * interpolate(f, [4, 14], [0, 1], clamp),
          }}
        >
          ZOREV
        </div>
        {e.full ? (
          <Img
            src={staticFile(e.product)}
            style={{
              position: "absolute",
              left: 0,
              top: 0,
              width: 1080,
              height: 1920,
              transformOrigin: `540px ${e.anchorY ?? bottom}px`,
              transform: `scale(${0.94 + 0.06 * pk})`,
              opacity: Math.min(1, pk * 1.4),
            }}
          />
        ) : (
          <Img
            src={staticFile(e.product)}
            style={{
              position: "absolute",
              left: 540 - e.productW / 2,
              width: e.productW,
              bottom: 1920 - bottom,
              transformOrigin: "50% 100%",
              transform: `translateY(${(1 - pk) * 60}px) scale(${0.92 + 0.08 * pk})`,
              opacity: Math.min(1, pk * 1.4),
            }}
          />
        )}
        <div
          style={{
            position: "absolute",
            top: 872,
            left: 120,
            right: 120,
            textAlign: "center",
            transform: `translateY(${(1 - rise(6)) * 40}px)`,
            opacity: Math.min(1, rise(6) * 1.3),
          }}
        >
          <div
            style={{
              fontFamily: theme.display,
              fontWeight: theme.key === "nimbus" ? 900 : 800,
              fontSize: 104,
              lineHeight: 1,
              letterSpacing: theme.key === "hearth" ? "0.02em" : "0.06em",
              color: theme.ink,
              textShadow: "0 4px 30px rgba(0,0,0,0.55)",
            }}
          >
            {e.name}
          </div>
          <div style={{ marginTop: 10, fontFamily: theme.body, fontWeight: 600, fontSize: 40, lineHeight: 1.2, color: theme.dim }}>
            {e.sub}
          </div>
        </div>
        <div
          style={{
            position: "absolute",
            top: 1046,
            left: 120,
            right: 120,
            textAlign: "center",
            fontFamily: theme.display,
            fontWeight: 800,
            fontSize: 56,
            lineHeight: 1.15,
            color: theme.price ?? theme.accent,
            opacity: Math.min(1, rise(10) * 1.3),
            transform: `translateY(${(1 - rise(10)) * 30}px)`,
            textShadow: "0 2px 20px rgba(0,0,0,0.5)",
          }}
        >
          {e.price}
        </div>
        <div
          style={{
            position: "absolute",
            top: 1124,
            left: 0,
            right: 0,
            display: "flex",
            justifyContent: "center",
            opacity: Math.min(1, rise(14) * 1.3),
            transform: `scale(${0.9 + 0.1 * rise(14)})`,
          }}
        >
          <div
            style={{
              height: 68,
              padding: "0 44px",
              borderRadius: 34,
              display: "flex",
              alignItems: "center",
              background: theme.accent,
              color: theme.ctaInk ?? "#101014",
              fontFamily: "'V3 Sora'",
              fontWeight: 700,
              fontSize: 34,
              letterSpacing: "0.01em",
              boxShadow: `0 12px 40px ${theme.accent}66`,
            }}
          >
            {e.cta}
          </div>
        </div>
        {e.disclosure ? (
          <div
            style={{
              position: "absolute",
              top: 1206,
              left: 120,
              right: 120,
              textAlign: "center",
              fontFamily: "'V3 DMSans'",
              fontWeight: 600,
              fontSize: 26,
              lineHeight: 1.2,
              color: theme.ink,
              textShadow: "0 1px 8px rgba(0,0,0,0.7)",
              opacity: 0.92 * interpolate(f, [12, 20], [0, 1], clamp),
            }}
          >
            {e.disclosure}
          </div>
        ) : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ finishing layers
const Grain: React.FC<{ amount: number }> = ({ amount }) => {
  const f = useCurrentFrame();
  if (amount <= 0) return null;
  return (
    <Img
      src={staticFile(`v3/fx/grain${f % 4}.png`)}
      style={{ position: "absolute", inset: 0, width: "100%", height: "100%", opacity: amount, mixBlendMode: "overlay" }}
    />
  );
};

export const ZorevV3: React.FC<V3Props> = (p) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const theme = p.theme;
  const endFrom = p.end.from;
  return (
    <AbsoluteFill style={{ backgroundColor: "#000" }}>
      {p.shots.map((s) => (
        <Sequence key={s.id} from={fr(s.from)} durationInFrames={Math.max(1, fr(s.to) - fr(s.from))} premountFor={30}>
          <ShotView s={s} />
        </Sequence>
      ))}
      {/* legibility scrims (top for hooks/chips, lower-middle for captions) */}
      {t < endFrom ? (
        <>
          <AbsoluteFill style={{ background: `linear-gradient(180deg, ${theme.scrim} 0%, rgba(0,0,0,0) 34%)` }} />
          <AbsoluteFill style={{ background: `linear-gradient(0deg, rgba(0,0,0,0) 26%, ${theme.scrim} 52%, rgba(0,0,0,0) 72%)`, opacity: 0.55 }} />
        </>
      ) : null}
      {theme.vignette > 0 ? (
        <AbsoluteFill
          style={{ background: `radial-gradient(ellipse at 50% 46%, rgba(0,0,0,0) 52%, rgba(0,0,0,${theme.vignette}) 100%)` }}
        />
      ) : null}
      {p.flashes.map((fl, i) => {
        const d = fl.dur ?? 0.3;
        const o = interpolate(t, [fl.at - 0.03, fl.at, fl.at + d], [0, fl.amt ?? 0.7, 0], clamp);
        return o > 0 ? <AbsoluteFill key={i} style={{ backgroundColor: fl.color ?? "#fff", opacity: o, mixBlendMode: "screen" }} /> : null;
      })}
      {p.tag && t >= p.tag.from && t < p.tag.to ? (
        <div
          style={{
            position: "absolute",
            top: 274,
            left: 120,
            fontFamily: "'V3 DMSans'",
            fontWeight: 600,
            fontSize: 21,
            letterSpacing: "0.24em",
            color: "rgba(255,255,255,0.72)",
            textShadow: "0 1px 6px rgba(0,0,0,0.6)",
          }}
        >
          {p.tag.text}
        </div>
      ) : null}
      {p.hooks.map((h, i) => (t >= h.from && t < h.to ? <HookView key={i} h={h} theme={theme} t={t} /> : null))}
      {p.chips.map((c, i) => (t >= c.from && t < c.to ? <ChipView key={i} c={c} theme={theme} t={t} /> : null))}
      {t < endFrom ? <CaptionLayer caps={p.captions} theme={theme} t={t} /> : null}
      <Sequence from={fr(endFrom)} durationInFrames={Math.max(1, fr(p.duration) - fr(endFrom))}>
        <EndCard e={p.end} theme={theme} dur={p.duration - endFrom} />
      </Sequence>
      <Grain amount={theme.grain} />
      {p.safeOverlay ? (
        <AbsoluteFill>
          <div style={{ position: "absolute", left: 120, top: 270, width: 840, height: 978, border: "3px dashed #00ff88" }} />
          <div style={{ position: "absolute", left: 960, top: 1248, right: 0, bottom: 0, background: "rgba(255,0,80,0.18)" }} />
        </AbsoluteFill>
      ) : null}
      {p.watermark ? (
        <div
          style={{
            position: "absolute",
            top: 210,
            left: 0,
            right: 0,
            textAlign: "center",
            fontFamily: "'V3 DMSans'",
            fontWeight: 700,
            fontSize: 26,
            color: "#ff5a5a",
            letterSpacing: "0.08em",
          }}
        >
          {p.watermark}
        </div>
      ) : null}
      {p.audio ? <Html5Audio src={staticFile(p.audio)} /> : null}
    </AbsoluteFill>
  );
};
