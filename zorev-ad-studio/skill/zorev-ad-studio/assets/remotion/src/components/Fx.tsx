import React from "react";
import { AbsoluteFill, Img, interpolate, random, staticFile, useCurrentFrame } from "remotion";
import { FxSpec } from "../types";

const FPS = 30;

// Light, not "effects": a warm/cool bloom on reveals, a short flash on cuts, a dip to dark for "lights off".
export const Fx: React.FC<{ fx: FxSpec[] }> = ({ fx }) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {fx
        .filter((e) => e.type !== "punch" && t >= e.at && t < e.at + e.dur)
        .map((e, i) => {
          const k = (t - e.at) / e.dur;
          const s = e.strength ?? 1;
          if (e.type === "flash") {
            const o = interpolate(k, [0, 0.12, 1], [0, 0.85 * s, 0]);
            return <AbsoluteFill key={i} style={{ background: e.color ?? "#fff", opacity: o, mixBlendMode: "screen" }} />;
          }
          if (e.type === "dark") {
            const o = interpolate(k, [0, 0.15, 0.85, 1], [0, s, s, 0]);
            return <AbsoluteFill key={i} style={{ background: "#000", opacity: o }} />;
          }
          if (e.type === "leak") {
            const o = interpolate(k, [0, 0.25, 0.7, 1], [0, 0.75 * s, 0.5 * s, 0]);
            const x = 20 + 60 * k;
            const y = 30 + 25 * Math.sin(k * Math.PI);
            const c = e.color ?? "#ffb36b";
            return (
              <AbsoluteFill
                key={i}
                style={{
                  opacity: o,
                  mixBlendMode: "screen",
                  background: `radial-gradient(45% 35% at ${x}% ${y}%, ${c} 0%, ${c}00 70%), radial-gradient(35% 30% at ${100 - x}% ${100 - y}%, ${c}aa 0%, ${c}00 70%)`,
                }}
              />
            );
          }
          // glitch: thin colour bars for a few frames
          const bars = [0, 1, 2, 3, 4].map((j) => ({
            top: random(`g${e.at}-${frame}-${j}`) * 1920,
            h: 8 + random(`h${e.at}-${frame}-${j}`) * 60,
            dx: (random(`x${e.at}-${frame}-${j}`) - 0.5) * 80,
          }));
          return (
            <AbsoluteFill key={i} style={{ mixBlendMode: "screen", opacity: 0.6 * s * (1 - k) }}>
              {bars.map((b, j) => (
                <div key={j} style={{ position: "absolute", left: b.dx, top: b.top, width: 1080, height: b.h, background: j % 2 ? "#ff2bd6" : "#27e1ff", opacity: 0.35 }} />
              ))}
            </AbsoluteFill>
          );
        })}
    </AbsoluteFill>
  );
};

// a scale punch on the picture (not the text) at cut points
export const punchAt = (fx: FxSpec[], t: number) => {
  let z = 1;
  for (const e of fx) {
    if (e.type !== "punch" || t < e.at || t >= e.at + e.dur) continue;
    const k = (t - e.at) / e.dur;
    z *= 1 + (e.strength ?? 0.06) * (1 - k) * (1 - k);
  }
  return z;
};

// film grain (pre-generated noise tiles, a different one each frame) and a soft vignette
export const Finish: React.FC<{ grain: number; vignette: number }> = ({ grain, vignette }) => {
  const frame = useCurrentFrame();
  const tile = frame % 6;
  const ox = Math.floor(random(`gx${frame}`) * 256);
  const oy = Math.floor(random(`gy${frame}`) * 256);
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {vignette > 0 ? (
        <AbsoluteFill style={{ background: `radial-gradient(120% 85% at 50% 45%, rgba(0,0,0,0) 55%, rgba(0,0,0,${vignette}) 100%)` }} />
      ) : null}
      {grain > 0 ? (
        <AbsoluteFill
          style={{
            backgroundImage: `url(${staticFile(`fx/grain${tile}.png`)})`,
            backgroundPosition: `${ox}px ${oy}px`,
            backgroundSize: "256px 256px",
            opacity: grain,
            mixBlendMode: "overlay",
          }}
        />
      ) : null}
      <Img src={staticFile("fx/grain0.png")} style={{ display: "none" }} />
    </AbsoluteFill>
  );
};
