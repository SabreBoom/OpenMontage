import React from 'react';
import {Composition} from 'remotion';
import {Ad, Thumb} from './Ad';
import type {AdProps} from './types';

const empty: AdProps = {id: 'x', duration: 3, theme: {key: 'hearth', ink: '#fff', accent: '#ffb347', accent2: '#fff', display: 'sans-serif', body: 'sans-serif', grain: 0, vignette: 0},
  shots: [], captions: [], chips: [], end: {from: 2, name: 'X', sub: '', price: '', cta: '', product: '', disclosure: ''}};

export const Root: React.FC = () => (
  <>
    <Composition id="ZorevOriginal" component={Ad} fps={30} width={1080} height={1920} durationInFrames={90} defaultProps={empty}
      calculateMetadata={({props}) => ({durationInFrames: Math.round((props as AdProps).duration * 30)})} />
    <Composition id="ZorevThumb" component={Thumb} fps={30} width={1080} height={1920} durationInFrames={30} defaultProps={empty as any} />
  </>
);
