import React from 'react';
import { Composition } from 'remotion';
import { Andalus } from './Andalus';
import data from './timeline.json';

const FPS = 30;

export const RemotionRoot: React.FC = () => {
  const frames = Math.round((data as any).total * FPS);
  return (
    <>
      <Composition
        id="Andalus"
        component={Andalus as any}
        durationInFrames={frames}
        fps={FPS}
        width={1080}
        height={1920}
      />
    </>
  );
};
