import React from "react";
import { Composition } from "remotion";
import { ZorevV3 } from "./v3/ZorevV3";
import { ZorevV3Thumb, ThumbV3 } from "./v3/ZorevV3Thumb";
import { Theme, V3Props } from "./v3/types";

export const FPS = 30;

// V3 ads are always rendered with --props=props/v3/<id>.json; these are placeholders only.
const theme: Theme = {
  key: "hearth",
  ink: "#fff6ea",
  dim: "#e8d6c0",
  accent: "#ffb066",
  accent2: "#ff7a3d",
  panel: "rgba(20,12,8,0.6)",
  display: "'V3 Fraunces', 'V3 Emoji'",
  body: "'V3 Fraunces', 'V3 Emoji'",
  grain: 0.05,
  vignette: 0.35,
  scrim: "rgba(0,0,0,0.6)",
};

const def: V3Props = {
  id: "placeholder",
  duration: 2,
  theme,
  shots: [{ id: "b", kind: "color", from: 0, to: 2, color: "#000" }],
  captions: [],
  hooks: [],
  chips: [],
  flashes: [],
  end: { from: 99, bg: "", product: "", productW: 400, name: "", sub: "", price: "", cta: "" },
};

const thumbDef: ThumbV3 = { theme, bg: "v3/fx/grain0.png", title: "TITLE", name: "NAME", sub: "Sub", price: "$0" };

export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="ZorevV3"
      component={ZorevV3}
      width={1080}
      height={1920}
      fps={FPS}
      durationInFrames={60}
      defaultProps={def}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.round(props.duration * FPS) })}
    />
    <Composition id="ZorevV3Thumb" component={ZorevV3Thumb} width={1080} height={1920} fps={FPS} durationInFrames={1} defaultProps={thumbDef} />
  </>
);
