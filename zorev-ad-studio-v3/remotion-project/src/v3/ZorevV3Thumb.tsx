import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { HookView } from "./ZorevV3";
import { Hook, Theme } from "./types";
import "./fontsV3";

export type ThumbV3 = {
  theme: Theme;
  bg: string;
  title: string;
  hi?: string[];
  name: string;
  sub: string;
  price: string;
  hook?: Partial<Hook>;
};

export const ZorevV3Thumb: React.FC<ThumbV3> = (p) => {
  const th = p.theme;
  return (
    <AbsoluteFill style={{ backgroundColor: "#000" }}>
      <Img src={staticFile(p.bg)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      <AbsoluteFill style={{ background: `linear-gradient(180deg, ${th.scrim} 0%, rgba(0,0,0,0) 40%)` }} />
      <AbsoluteFill style={{ background: `linear-gradient(0deg, rgba(0,0,0,0.75) 0%, rgba(0,0,0,0) 45%)` }} />
      <HookView h={{ from: 0, to: 99, text: p.title, hi: p.hi, ...(p.hook ?? {}) }} theme={th} t={1} />
      <div style={{ position: "absolute", top: 1040, left: 120, right: 120, textAlign: "center" }}>
        <div
          style={{
            fontFamily: th.display,
            fontWeight: 800,
            fontSize: 92,
            letterSpacing: th.key === "hearth" ? "0.02em" : "0.06em",
            color: th.ink,
            lineHeight: 1,
            textShadow: "0 4px 24px rgba(0,0,0,0.6)",
          }}
        >
          {p.name}
        </div>
        <div style={{ marginTop: 12, fontFamily: th.body, fontWeight: 600, fontSize: 38, color: th.dim }}>
          {p.sub} · <span style={{ color: th.accent }}>{p.price}</span>
        </div>
      </div>
      <div
        style={{
          position: "absolute",
          top: 292,
          left: 0,
          right: 0,
          textAlign: "center",
          fontFamily: "'V3 Sora'",
          fontWeight: 600,
          fontSize: 26,
          letterSpacing: "0.55em",
          color: "rgba(255,255,255,0.8)",
        }}
      >
        ZOREV
      </div>
    </AbsoluteFill>
  );
};
