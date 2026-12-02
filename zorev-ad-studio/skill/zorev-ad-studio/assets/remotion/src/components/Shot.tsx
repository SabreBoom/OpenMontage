import React from "react";
import { AbsoluteFill, Easing, Img, OffthreadVideo, interpolate, staticFile, useCurrentFrame } from "remotion";
import { Grade, Layer, ShotSpec } from "../types";

const FPS = 30;

const mix = (a: number | undefined, b: number | undefined, def: number, t: number) => {
  const x = a ?? def;
  const y = b ?? def;
  return x + (y - x) * t;
};

export const lerpGrade = (from: Grade, to: Grade, t: number): Grade => ({
  sat: mix(from.sat, to.sat, 1, t),
  bright: mix(from.bright, to.bright, 1, t),
  contrast: mix(from.contrast, to.contrast, 1, t),
  hue: mix(from.hue, to.hue, 0, t),
  sepia: mix(from.sepia, to.sepia, 0, t),
  blur: mix(from.blur, to.blur, 0, t),
  tint: to.tint ?? from.tint,
  tintOpacity: mix(from.tint ? from.tintOpacity ?? 0.3 : 0, to.tint ? to.tintOpacity ?? 0.3 : 0, 0, t),
  tintBlend: to.tintBlend ?? from.tintBlend,
});

export const gradeCss = (g: Grade = {}) => {
  const p: string[] = [];
  if (g.bright !== undefined && g.bright !== 1) p.push(`brightness(${g.bright.toFixed(3)})`);
  if (g.contrast !== undefined && g.contrast !== 1) p.push(`contrast(${g.contrast.toFixed(3)})`);
  if (g.sat !== undefined && g.sat !== 1) p.push(`saturate(${g.sat.toFixed(3)})`);
  if (g.sepia) p.push(`sepia(${g.sepia.toFixed(3)})`);
  if (g.hue) p.push(`hue-rotate(${g.hue.toFixed(1)}deg)`);
  if (g.blur) p.push(`blur(${g.blur.toFixed(1)}px)`);
  return p.length ? p.join(" ") : undefined;
};

const Tint: React.FC<{ g: Grade }> = ({ g }) =>
  g.tint && (g.tintOpacity ?? 0) > 0.001 ? (
    <AbsoluteFill style={{ background: g.tint, opacity: g.tintOpacity, mixBlendMode: g.tintBlend ?? "soft-light" }} />
  ) : null;

const Media: React.FC<{ src: string; start: number; kind: "video" | "image"; objectPosition?: string; rate?: number }> = ({
  src,
  start,
  kind,
  objectPosition,
  rate,
}) => {
  const style: React.CSSProperties = { width: "100%", height: "100%", objectFit: "cover", objectPosition };
  if (kind === "image") return <Img src={staticFile(src)} style={style} />;
  return (
    <OffthreadVideo
      src={staticFile(src)}
      trimBefore={Math.round(start * FPS)}
      muted
      playbackRate={rate ?? 1}
      style={style}
      transparent={false}
    />
  );
};

const StackBand: React.FC<{ layer: Layer; i: number; n: number; frame: number; dur: number }> = ({ layer, i, n, frame, dur }) => {
  const h = 1920 / n;
  // each band slides in from alternate sides, a beat apart
  const t = interpolate(frame, [i * 4, i * 4 + 9], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  const x = (1 - t) * (i % 2 === 0 ? -1080 : 1080);
  const z = interpolate(frame, [0, dur], [1.04, 1.12]);
  return (
    <div style={{ position: "absolute", left: 0, top: i * h, width: 1080, height: h, overflow: "hidden", transform: `translateX(${x}px)` }}>
      <div style={{ width: "100%", height: "100%", transform: `scale(${z})`, filter: gradeCss(layer.grade) }}>
        <Media src={layer.src} start={layer.start} kind="video" objectPosition={`50% ${Math.round((layer.focusY ?? 0.3) * 100)}%`} />
      </div>
      {i < n - 1 ? <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: 6, background: "#08080a" }} /> : null}
    </div>
  );
};

export const Shot: React.FC<{ shot: ShotSpec }> = ({ shot }) => {
  const frame = useCurrentFrame();
  const dur = Math.max(1, Math.round((shot.to - shot.from) * FPS));
  const p = Math.min(1, frame / dur);
  const [z0, z1] = shot.zoom ?? [1.0, 1.04];
  const scale = z0 + (z1 - z0) * Easing.inOut(Easing.sin)(p);
  const [fx, fy] = shot.focus ?? [0.5, 0.5];
  const [x0, y0, x1, y1] = shot.pan ?? [0, 0, 0, 0];
  const tx = x0 + (x1 - x0) * p;
  const ty = y0 + (y1 - y0) * p;

  const target = shot.grade ?? {};
  const g =
    shot.gradeFrom && shot.gradeRamp
      ? lerpGrade(shot.gradeFrom, target, Easing.inOut(Easing.cubic)(Math.min(1, frame / (shot.gradeRamp * FPS))))
      : target;

  let opacity = 1;
  if (shot.fadeIn) opacity *= interpolate(frame, [0, shot.fadeIn * FPS], [0, 1], { extrapolateRight: "clamp" });
  if (shot.fadeOut) opacity *= interpolate(frame, [dur - shot.fadeOut * FPS, dur], [1, 0], { extrapolateLeft: "clamp" });

  if (shot.kind === "black") return <AbsoluteFill style={{ background: "#000" }} />;

  if (shot.kind === "stack") {
    const layers = shot.layers ?? [];
    return (
      <AbsoluteFill style={{ background: "#08080a", opacity }}>
        {layers.map((l, i) => (
          <StackBand key={i} layer={l} i={i} n={layers.length} frame={frame} dur={dur} />
        ))}
      </AbsoluteFill>
    );
  }

  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#000", opacity }}>
      <AbsoluteFill
        style={{
          transform: `translate(${tx}px, ${ty}px) scale(${scale})`,
          transformOrigin: `${fx * 100}% ${fy * 100}%`,
          filter: gradeCss(g),
        }}
      >
        <Media src={shot.src!} start={shot.start ?? 0} kind={shot.kind} rate={shot.rate} objectPosition={`${fx * 100}% ${fy * 100}%`} />
      </AbsoluteFill>
      <Tint g={g} />
    </AbsoluteFill>
  );
};
