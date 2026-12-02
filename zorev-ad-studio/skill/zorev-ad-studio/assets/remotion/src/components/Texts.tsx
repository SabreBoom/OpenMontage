import React from "react";
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { TextSpec } from "../types";
import { emoji, sans, serif, serifItalic } from "./fonts";

const FPS = 30;

// Emoji are drawn with the colour emoji font so they render the same on every machine.
const withEmoji = (s: string) =>
  s.split(/(\p{Extended_Pictographic}️?)/u).map((part, i) =>
    /\p{Extended_Pictographic}/u.test(part) ? (
      <span key={i} style={{ fontFamily: emoji, WebkitTextStroke: 0, marginLeft: 6 }}>
        {part}
      </span>
    ) : (
      <React.Fragment key={i}>{part}</React.Fragment>
    ),
  );

// The hook: native-looking text stickers (one rounded box per line), popped in on the first frames.
const Hook: React.FC<{ s: TextSpec; local: number; dur: number; accent: string }> = ({ s, local, dur, accent }) => {
  const { fps } = useVideoConfig();
  const lines = s.text.split("\n");
  const out = interpolate(local, [dur - 5, dur], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: s.y ?? 330, display: "flex", flexDirection: "column", alignItems: "center", gap: 10, opacity: out }}>
      {lines.map((ln, i) => {
        const sp = spring({ frame: local - i * 3, fps, config: { damping: 11, stiffness: 190, mass: 0.6 } });
        return (
          <div
            key={i}
            style={{
              transform: `scale(${0.55 + 0.45 * sp}) rotate(${(1 - sp) * (i % 2 ? 3 : -3)}deg)`,
              opacity: Math.min(1, sp * 1.6),
              background: i === lines.length - 1 ? accent : "#ffffff",
              color: "#0b0b0d",
              fontFamily: sans,
              fontWeight: 700,
              fontSize: s.size ?? 82,
              lineHeight: 1.08,
              letterSpacing: "-0.02em",
              padding: "10px 30px 14px",
              borderRadius: 22,
              boxShadow: "0 14px 40px rgba(0,0,0,0.35)",
              whiteSpace: "nowrap",
            }}
          >
            {withEmoji(ln)}
          </div>
        );
      })}
    </div>
  );
};

const Chip: React.FC<{ s: TextSpec; local: number; dur: number; accent: string }> = ({ s, local, dur, accent }) => {
  const inn = interpolate(local, [0, 8], [0, 1], { extrapolateRight: "clamp", easing: Easing.out(Easing.back(1.6)) });
  const out = interpolate(local, [dur - 6, dur], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: s.y ?? 1260, display: "flex", justifyContent: "center", opacity: Math.min(inn, out) }}>
      <div
        style={{
          transform: `translateY(${(1 - inn) * 26}px)`,
          fontFamily: sans,
          fontWeight: 600,
          fontSize: s.size ?? 44,
          color: "#f4f1ea",
          background: "rgba(12,12,16,0.58)",
          border: `2px solid ${accent}`,
          backdropFilter: "blur(8px)",
          padding: "14px 34px",
          borderRadius: 999,
          letterSpacing: "0.01em",
          whiteSpace: "nowrap",
        }}
      >
        {withEmoji(s.text)}
      </div>
    </div>
  );
};

// The product name, set in ZOREV's Cormorant, on the hero shot.
const Super: React.FC<{ s: TextSpec; local: number; dur: number; accent: string }> = ({ s, local, dur, accent }) => {
  const inn = interpolate(local, [0, 18], [0, 1], { extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  const out = interpolate(local, [dur - 6, dur], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: s.y ?? 420, textAlign: "center", opacity: Math.min(inn, out) }}>
      <div
        style={{
          fontFamily: serif,
          fontWeight: 500,
          fontSize: s.size ?? 190,
          color: "#f4f1ea",
          letterSpacing: `${0.02 + (1 - inn) * 0.18}em`,
          filter: `blur(${(1 - inn) * 10}px)`,
          textShadow: `0 0 40px ${accent}66, 0 6px 30px rgba(0,0,0,0.5)`,
          lineHeight: 1,
        }}
      >
        {s.text}
      </div>
      <div style={{ margin: "18px auto 0", width: 120 * inn, height: 2, background: accent }} />
      <div style={{ marginTop: 16, fontFamily: sans, fontWeight: 600, fontSize: 30, letterSpacing: "0.42em", color: "rgba(244,241,234,0.85)" }}>
        BY ZOREV
      </div>
    </div>
  );
};

// Lines that land one by one (the quiet rain section).
const List: React.FC<{ s: TextSpec; t: number; dur: number }> = ({ s, t, dur }) => {
  const out = interpolate(t, [s.to - 0.3, s.to], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  void dur;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, top: s.y ?? 560, textAlign: "center", opacity: out }}>
      <div
        style={{
          position: "absolute",
          left: -100,
          right: -100,
          top: -140,
          bottom: -140,
          background: "radial-gradient(50% 50% at 50% 50%, rgba(6,10,18,0.62) 0%, rgba(6,10,18,0.35) 45%, rgba(6,10,18,0) 72%)",
        }}
      />
      {(s.items ?? []).map((it, i) => {
        const k = interpolate(t, [it.at, it.at + 0.6], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
        return (
          <div
            key={i}
            style={{
              fontFamily: serifItalic,
              fontStyle: "italic",
              fontWeight: 500,
              fontSize: s.size ?? 124,
              color: "#f4f1ea",
              opacity: k,
              filter: `blur(${(1 - k) * 8}px)`,
              transform: `translateY(${(1 - k) * 20}px)`,
              textShadow: "0 2px 4px rgba(0,0,0,0.6), 0 4px 30px rgba(0,0,0,0.65)",
              lineHeight: 1.1,
              position: "relative",
            }}
          >
            {it.text}
          </div>
        );
      })}
    </div>
  );
};

export const Texts: React.FC<{ texts: TextSpec[]; accent: string }> = ({ texts, accent }) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {texts
        .filter((s) => t >= s.from && t < s.to)
        .map((s, i) => {
          const local = (t - s.from) * FPS;
          const dur = (s.to - s.from) * FPS;
          // a hook that opens the ad is already mid-pop on frame 0
          if (s.type === "hook") return <Hook key={i} s={s} local={s.from === 0 ? local + 9 : local} dur={s.from === 0 ? dur + 9 : dur} accent={accent} />;
          if (s.type === "chip") return <Chip key={i} s={s} local={local} dur={dur} accent={accent} />;
          if (s.type === "super") return <Super key={i} s={s} local={local} dur={dur} accent={accent} />;
          return <List key={i} s={s} t={t} dur={dur} />;
        })}
    </AbsoluteFill>
  );
};
