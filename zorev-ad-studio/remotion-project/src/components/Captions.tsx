import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { CapGroup } from "../types";
import { sans } from "./fonts";

const FPS = 30;

// Word-synced captions: one short phrase at a time, the spoken word lit in the product's accent.
// Placed by build_ad.py inside Meta's 9:16 safe area (clear of the top 14 % and bottom 35 %).
export const Captions: React.FC<{ groups: CapGroup[]; accent: string }> = ({ groups, accent }) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const g = groups.find((x) => t >= x.a && t < x.b);
  if (!g) return null;
  const local = (t - g.a) * FPS;
  const enter = interpolate(local, [0, 5], [0, 1], { extrapolateRight: "clamp", easing: Easing.out(Easing.cubic) });
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <div
        style={{
          position: "absolute",
          left: 70,
          right: 70,
          top: g.y,
          transform: `translateY(-50%) translateY(${(1 - enter) * 14}px) scale(${0.94 + 0.06 * enter})`,
          opacity: enter,
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          columnGap: 20,
          rowGap: 0,
          fontFamily: sans,
          fontWeight: 700,
          fontSize: 78,
          lineHeight: 1.12,
          letterSpacing: "-0.01em",
          textAlign: "center",
        }}
      >
        {g.words.map((w, i) => {
          const active = t >= w.a && t < Math.max(w.b, w.a + 0.12);
          const spoken = t >= w.a;
          const pop = interpolate((t - w.a) * FPS, [0, 3, 7], [1, 1.1, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
          return (
            <span
              key={i}
              style={{
                color: active ? accent : spoken ? "#ffffff" : "rgba(255,255,255,0.9)",
                transform: `scale(${active ? pop : 1})`,
                display: "inline-block",
                WebkitTextStroke: "9px rgba(8,8,10,0.92)",
                paintOrder: "stroke fill",
                textShadow: "0 4px 18px rgba(0,0,0,0.55)",
              }}
            >
              {w.w}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
