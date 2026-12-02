import React from "react";
import { AbsoluteFill, Easing, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { EndCardSpec } from "../types";
import { sans, serif } from "./fonts";

const FPS = 30;

// ZOREV end card: the store's own product photo, name in Cormorant, the live price and offers, one CTA.
// Everything sits between y 250 and 1400 and inside x 140..940 (clear of the Reels UI on the right and bottom).
export const EndCard: React.FC<{ e: EndCardSpec; accent: string; glow: string }> = ({ e, accent, glow }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / FPS - e.from;
  if (t < 0) return null;
  const f = t * FPS;
  const bgIn = interpolate(f, [0, 10], [0, 1], { extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  const rise = (delay: number) => spring({ frame: f - delay, fps, config: { damping: 16, stiffness: 140, mass: 0.7 } });
  const img = rise(2);
  const name = rise(8);
  const price = rise(13);
  const ship = rise(17);
  const cta = rise(22);
  const ctaPulse = 1 + 0.025 * Math.sin(Math.max(0, f - 40) / 7) * Math.min(1, Math.max(0, (f - 40) / 10));
  const [fx, fy] = e.imageFocus ?? [0.5, 0.5];
  const slowZoom = interpolate(f, [0, 150], [1.04, 1.1]);
  return (
    <AbsoluteFill style={{ opacity: bgIn }}>
      <AbsoluteFill style={{ background: "#08080a" }} />
      <AbsoluteFill style={{ transform: `scale(${slowZoom * 1.2})`, filter: "blur(38px) brightness(0.45) saturate(1.2)" }}>
        <Img src={staticFile(e.image)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      </AbsoluteFill>
      <AbsoluteFill style={{ background: `radial-gradient(60% 40% at 50% 30%, ${glow}33 0%, rgba(8,8,10,0) 70%), linear-gradient(180deg, rgba(8,8,10,0.35) 0%, rgba(8,8,10,0.55) 45%, rgba(8,8,10,0.92) 100%)` }} />
      <div
        style={{
          position: "absolute",
          left: 240,
          top: 250,
          width: 600,
          height: 600,
          borderRadius: 44,
          overflow: "hidden",
          transform: `translateY(${(1 - img) * 60}px) scale(${0.92 + 0.08 * img})`,
          opacity: img,
          boxShadow: `0 30px 80px rgba(0,0,0,0.55), 0 0 0 2px ${accent}55, 0 0 90px ${glow}44`,
        }}
      >
        <Img src={staticFile(e.image)} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: `${fx * 100}% ${fy * 100}%`, transform: `scale(${slowZoom})` }} />
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 885, textAlign: "center", opacity: name, transform: `translateY(${(1 - name) * 30}px)` }}>
        <div style={{ fontFamily: serif, fontWeight: 500, fontSize: 150, lineHeight: 1, color: "#f4f1ea", letterSpacing: "0.01em" }}>{e.name}</div>
        <div style={{ marginTop: 14, fontFamily: sans, fontWeight: 600, fontSize: 28, letterSpacing: "0.34em", color: "rgba(244,241,234,0.72)" }}>
          {e.tagline.toUpperCase()}
        </div>
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 1112, display: "flex", justifyContent: "center", alignItems: "baseline", gap: 26, opacity: price, transform: `translateY(${(1 - price) * 24}px)` }}>
        <div style={{ fontFamily: sans, fontWeight: 700, fontSize: 92, color: accent, letterSpacing: "-0.02em" }}>{e.price}</div>
        {e.shipping ? (
          <div style={{ fontFamily: sans, fontWeight: 600, fontSize: 36, color: "#f4f1ea", opacity: ship }}>
            <span style={{ color: accent, marginRight: 8 }}>✓</span>
            {e.shipping}
          </div>
        ) : null}
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 1250, display: "flex", justifyContent: "center", opacity: cta, transform: `translateY(${(1 - cta) * 24}px) scale(${ctaPulse})` }}>
        <div
          style={{
            fontFamily: sans,
            fontWeight: 700,
            fontSize: 46,
            color: "#0b0b0d",
            background: accent,
            padding: "22px 58px",
            borderRadius: 999,
            boxShadow: `0 12px 40px ${glow}55`,
            letterSpacing: "0.01em",
          }}
        >
          Shop at {e.url} →
        </div>
      </div>
      {e.offer ? (
        <div style={{ position: "absolute", left: 0, right: 0, top: 1372, textAlign: "center", fontFamily: sans, fontWeight: 500, fontSize: 32, color: "rgba(244,241,234,0.82)", opacity: cta }}>
          {e.offer}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
