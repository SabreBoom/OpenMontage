import React from "react";
import { AbsoluteFill, Html5Audio, Sequence, staticFile, useCurrentFrame } from "remotion";
import { AdProps } from "./types";
import { Shot } from "./components/Shot";
import { Captions } from "./components/Captions";
import { Texts } from "./components/Texts";
import { EndCard } from "./components/EndCard";
import { Finish, Fx, punchAt } from "./components/Fx";
import { sans } from "./components/fonts";

const FPS = 30;
const fr = (s: number) => Math.round(s * FPS);

export const ZorevAd: React.FC<AdProps> = (p) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const z = punchAt(p.fx, t);
  const inEnd = t >= p.endcard.from;
  return (
    <AbsoluteFill style={{ background: "#08080a" }}>
      <AbsoluteFill style={{ transform: `scale(${z})` }}>
        {p.shots.map((s, i) => (
          <Sequence key={i} from={fr(s.from)} durationInFrames={Math.max(1, fr(s.to) - fr(s.from))} layout="none">
            <AbsoluteFill>
              <Shot shot={s} />
            </AbsoluteFill>
          </Sequence>
        ))}
      </AbsoluteFill>
      <Fx fx={p.fx} />
      <Finish grain={p.grain ?? 0.07} vignette={p.vignette ?? 0.35} />
      <EndCard e={p.endcard} accent={p.accent} glow={p.glow} />
      {!inEnd ? <Texts texts={p.texts} accent={p.accent} /> : null}
      {!inEnd ? <Captions groups={p.captions} accent={p.accent} /> : null}
      {p.disclosure ? (
        <div
          style={{
            position: "absolute",
            left: 48,
            top: 206,
            fontFamily: sans,
            fontWeight: 500,
            fontSize: 22,
            letterSpacing: "0.02em",
            color: "rgba(255,255,255,0.78)",
            textShadow: "0 1px 6px rgba(0,0,0,0.7)",
          }}
        >
          {p.disclosure}
        </div>
      ) : null}
      {p.audio ? <Html5Audio src={staticFile(p.audio)} /> : null}
    </AbsoluteFill>
  );
};
