import React from "react";
import { Composition } from "remotion";
import { ZorevAd } from "./ZorevAd";
import { AdProps } from "./types";
import hearth from "../props/hearth.json";

export const FPS = 30;

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="ZorevAd"
      component={ZorevAd}
      width={1080}
      height={1920}
      fps={FPS}
      durationInFrames={Math.round((hearth as AdProps).duration * FPS)}
      defaultProps={hearth as AdProps}
      calculateMetadata={({ props }) => ({ durationInFrames: Math.round(props.duration * FPS) })}
    />
  );
};
