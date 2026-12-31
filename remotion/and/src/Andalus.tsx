import React from 'react';
import {
  AbsoluteFill,
  Img,
  Sequence,
  staticFile,
  useCurrentFrame,
  interpolate,
  spring,
  useVideoConfig,
  Easing,
} from 'remotion';
import data from './timeline.json';

const FPS = 30;
const FADE = 14; // ~0.45s
const GOLD = '#ffcf4d';
const CREAM = '#f7e7c6';

const D: any = data;

type Word = { w: string; t0: number; t1: number };
type Shot = { img: string; start: number; dur: number; motion: string; contain: boolean; flip: boolean };
type Seg = {
  type: string;
  start: number;
  end: number;
  imgs: string[];
  id?: string;
  text?: string;
  words?: Word[];
  lines?: string[];
  lineTimes?: number[];
  card?: string | null;
};

const Fonts: React.FC = () => (
  <style>{`
    @font-face { font-family: 'Amiri'; font-weight: 400; src: url(${staticFile('fonts/Amiri-Regular.ttf')}) format('truetype'); }
    @font-face { font-family: 'Amiri'; font-weight: 700; src: url(${staticFile('fonts/Amiri-Bold.ttf')}) format('truetype'); }
  `}</style>
);

/* ---------------- shots ---------------- */

const ShotView: React.FC<{ s: Shot; i: number; durFrames: number }> = ({ s, i, durFrames }) => {
  const frame = useCurrentFrame();
  const p = Math.min(1, frame / Math.max(1, durFrames - 1));

  let scale = 1.05;
  let tx = 0;
  let ty = 0;
  switch (s.motion) {
    case 'out':
      scale = 1.24 - 0.21 * p;
      ty = (s.flip ? -1 : 1) * (p - 0.5) * 3;
      break;
    case 'pan_r':
      scale = 1.2;
      tx = (0.5 - p) * 9;
      break;
    case 'pan_l':
      scale = 1.2;
      tx = (p - 0.5) * 9;
      break;
    case 'up':
      scale = 1.2;
      ty = (0.5 - p) * 7;
      break;
    case 'down':
      scale = 1.2;
      ty = (p - 0.5) * 7;
      break;
    case 'in':
    default:
      scale = 1.03 + 0.2 * p;
      tx = (s.flip ? -1 : 1) * (p - 0.5) * 3;
      ty = (p - 0.5) * 2;
      break;
  }

  const opacity = i === 0 ? 1 : interpolate(frame, [0, FADE], [0, 1], { extrapolateRight: 'clamp' });

  if (s.contain) {
    return (
      <AbsoluteFill style={{ opacity, backgroundColor: '#000' }}>
        <Img
          src={staticFile(`img/${s.img}.jpg`)}
          style={{
            position: 'absolute',
            width: '100%',
            height: '100%',
            objectFit: 'cover',
            filter: 'blur(28px) brightness(0.5) saturate(0.9)',
            transform: `scale(${1.15 + 0.06 * p})`,
          }}
        />
        <AbsoluteFill style={{ justifyContent: 'center', alignItems: 'center' }}>
          <Img
            src={staticFile(`img/${s.img}.jpg`)}
            style={{
              width: '92%',
              height: 'auto',
              maxHeight: '72%',
              objectFit: 'contain',
              transform: `scale(${1.06 - 0.06 * p})`,
              filter: 'drop-shadow(0 24px 60px rgba(0,0,0,0.65))',
            }}
          />
        </AbsoluteFill>
      </AbsoluteFill>
    );
  }

  return (
    <AbsoluteFill style={{ opacity, overflow: 'hidden', backgroundColor: '#000' }}>
      <Img
        src={staticFile(`img/${s.img}.jpg`)}
        style={{
          position: 'absolute',
          left: 0,
          top: 0,
          width: '100%',
          height: '100%',
          objectFit: 'cover',
          transform: `translate(${tx}%, ${ty}%) scale(${scale})`,
        }}
      />
    </AbsoluteFill>
  );
};

/* ---------------- captions ---------------- */

const chunk = <T,>(arr: T[], n: number): T[][] => {
  const out: T[][] = [];
  for (let i = 0; i < arr.length; i += n) out.push(arr.slice(i, i + n));
  return out;
};

const CaptionSeq: React.FC<{ seg: Seg; big?: boolean }> = ({ seg, big }) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const words = seg.words || [];
  const lines = chunk(words, 3);
  if (lines.length === 0) return null;

  let li = 0;
  for (let i = 0; i < lines.length; i++) {
    if (t + 0.06 >= lines[i][0].t0) li = i;
  }
  const line = lines[li];
  const lineStartF = Math.round(line[0].t0 * FPS);
  const since = frame - lineStartF;
  const op = interpolate(since, [0, 5], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const dy = interpolate(since, [0, 5], [18, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  return (
    <AbsoluteFill
      style={{
        justifyContent: big ? 'center' : 'flex-end',
        alignItems: 'center',
        paddingBottom: big ? 0 : 300,
        direction: 'rtl',
      }}
    >
      <div
        style={{
          opacity: op,
          transform: `translateY(${dy}px)`,
          fontFamily: 'Amiri, serif',
          fontWeight: 700,
          fontSize: big ? 118 : 82,
          lineHeight: 1.25,
          color: '#ffffff',
          textShadow: '0 6px 24px rgba(0,0,0,0.92), 0 0 3px rgba(0,0,0,0.95)',
          textAlign: 'center',
          maxWidth: 960,
          padding: '0 40px',
          whiteSpace: 'nowrap',
        }}
      >
        {line.map((w, k) => {
          const active = t >= w.t0 - 0.03 && t < w.t1 + 0.04;
          const sinceW = (t - w.t0) * FPS;
          const pop = active ? interpolate(sinceW, [0, 4, 9], [1, 1.18, 1.06], { extrapolateRight: 'clamp' }) : 1;
          return (
            <span
              key={k}
              style={{
                color: active ? GOLD : '#ffffff',
                margin: '0 12px',
                display: 'inline-block',
                transform: `scale(${pop}) translateY(${active ? -4 : 0}px)`,
                textShadow: active
                  ? '0 0 26px rgba(255,207,77,0.75), 0 6px 24px rgba(0,0,0,0.95)'
                  : '0 6px 24px rgba(0,0,0,0.92), 0 0 3px rgba(0,0,0,0.95)',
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

/* ---------------- poem ---------------- */

const PoemSeq: React.FC<{ seg: Seg }> = ({ seg }) => {
  const frame = useCurrentFrame();
  const lines = seg.lines || [];
  const dur = seg.end - seg.start;
  const weights = lines.map((l) => Math.max(4, l.replace(/[\u064B-\u0652\u0670\u0640]/g, '').length));
  const total = weights.reduce((a, b) => a + b, 0);
  let acc = 0;
  const starts = seg.lineTimes
    ? seg.lineTimes.map((t) => Math.min(dur, t))
    : weights.map((w) => {
        const s = acc / total;
        acc += w;
        return s * dur;
      });
  const t = frame / FPS;
  const isTitle = seg.card === 'title';
  const isEnd = seg.card === 'end';
  const titleOp = isTitle ? interpolate(t, [0.2, 0.8, 3.0, 3.8], [0, 1, 1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }) : 0;

  return (
    <AbsoluteFill style={{ direction: 'rtl' }}>
      {isTitle && (
        <AbsoluteFill style={{ justifyContent: 'flex-start', alignItems: 'center', paddingTop: 300 }}>
          <div style={{ opacity: titleOp, transform: `translateY(${(1 - titleOp) * 24}px)`, textAlign: 'center' }}>
            <div
              style={{
                fontFamily: 'Amiri, serif',
                fontWeight: 700,
                fontSize: 118,
                backgroundImage: 'linear-gradient(90deg,#ffcf4d,#fff6d8,#ffcf4d)',
                backgroundSize: '200% 100%',
                backgroundPosition: `${(frame * 3) % 200}% 0`,
                WebkitBackgroundClip: 'text',
                backgroundClip: 'text',
                color: 'transparent',
                filter: 'drop-shadow(0 8px 26px rgba(0,0,0,0.95))',
              }}
            >
              {D.title}
            </div>
            <div style={{ fontFamily: 'Amiri, serif', fontWeight: 700, fontSize: 62, color: CREAM, marginTop: 16, textShadow: '0 6px 22px rgba(0,0,0,0.95)' }}>
              {D.subtitle}
            </div>
            <div style={{ height: 4, width: 420 * titleOp, background: GOLD, margin: '26px auto 0', borderRadius: 4 }} />
          </div>
        </AbsoluteFill>
      )}

      <AbsoluteFill
        style={{
          justifyContent: isEnd ? 'flex-start' : 'center',
          alignItems: 'center',
          paddingTop: isEnd ? 380 : 0,
          paddingBottom: isEnd ? 0 : 380,
        }}
      >
        <div style={{ textAlign: 'center', maxWidth: 980, padding: '0 50px' }}>
          {lines.map((l, i) => {
            const f0 = starts[i] * FPS;
            const op = interpolate(frame - f0, [0, 12], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
            const dy = interpolate(frame - f0, [0, 12], [26, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
            return (
              <div
                key={i}
                style={{
                  opacity: op,
                  transform: `translateY(${dy}px)`,
                  fontFamily: 'Amiri, serif',
                  fontWeight: 700,
                  fontSize: 68,
                  lineHeight: 1.85,
                  color: CREAM,
                  textShadow: '0 6px 26px rgba(0,0,0,0.95)',
                }}
              >
                {l}
              </div>
            );
          })}
        </div>
      </AbsoluteFill>

      {isEnd && (
        <AbsoluteFill style={{ justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 170 }}>
          <div style={{ opacity: interpolate(t, [1.4, 2.2], [0, 1], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }), textAlign: 'center' }}>
            <div style={{ fontFamily: 'Amiri, serif', fontWeight: 700, fontSize: 54, color: GOLD, textShadow: '0 6px 22px rgba(0,0,0,0.95)' }}>{D.title}</div>
            <div style={{ fontFamily: 'Amiri, serif', fontSize: 30, color: CREAM, marginTop: 10, whiteSpace: 'pre-line', lineHeight: 1.6, textShadow: '0 4px 18px rgba(0,0,0,0.95)' }}>
              {'الصُّوَرُ: وِيكِيمِيدِيَا كُومِنْز\nالْأَبْيَاتُ: لِسَانُ الدِّينِ بْنُ الْخَطِيبِ، أَبُو الْبَقَاءِ الرُّنْدِيُّ'}
            </div>
          </div>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};

/* ---------------- chapter cards ---------------- */

const Flash: React.FC = () => {
  const frame = useCurrentFrame();
  const op = interpolate(frame, [0, 3, 12], [0.9, 0.45, 0], { extrapolateRight: 'clamp' });
  return <AbsoluteFill style={{ backgroundColor: '#fff7e0', opacity: op }} />;
};

const Dust: React.FC = () => {
  const frame = useCurrentFrame();
  const pts = new Array(30).fill(0).map((_, i) => {
    const r1 = ((i * 9301 + 49297) % 233280) / 233280;
    const r2 = ((i * 7919 + 104729) % 233280) / 233280;
    const r3 = ((i * 6151 + 7) % 233280) / 233280;
    const x = r1 * 100;
    const speed = 1.2 + r2 * 2.4;
    const y = ((r3 * 100 - (frame / 30) * speed * 0.6) % 110 + 110) % 110;
    const size = 3 + r3 * 7;
    const op = 0.10 + r2 * 0.22;
    return { left: `${x}%`, top: `${y}%`, width: size, height: size, opacity: op };
  });
  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      {pts.map((p, i) => (
        <div key={i} style={{ position: 'absolute', borderRadius: '50%', background: '#ffe9b0', ...p }} />
      ))}
    </AbsoluteFill>
  );
};

const ChapterCard: React.FC<{ ch: string[] }> = ({ ch }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s1 = spring({ frame, fps, config: { damping: 200 } });
  const s2 = spring({ frame: frame - 8, fps, config: { damping: 200 } });
  const ring = interpolate(frame, [0, 30], [0.4, 1.5], { extrapolateRight: 'clamp' });
  const ringOp = interpolate(frame, [0, 6, 30], [0, 0.55, 0], { extrapolateRight: 'clamp' });
  const shimmer = (frame * 3) % 200;
  return (
    <AbsoluteFill style={{ backgroundColor: 'rgba(0,0,0,0.72)', justifyContent: 'center', alignItems: 'center', direction: 'rtl' }}>
      <div
        style={{
          position: 'absolute',
          width: 620,
          height: 620,
          borderRadius: '50%',
          border: '3px solid #ffcf4d',
          opacity: ringOp,
          transform: `scale(${ring})`,
        }}
      />
      <div style={{ textAlign: 'center' }}>
        <div style={{ fontFamily: 'Amiri, serif', fontWeight: 700, fontSize: 54, letterSpacing: 2, color: GOLD, opacity: s1, transform: `translateY(${(1 - s1) * 20}px)` }}>
          {ch[0]}
        </div>
        <div style={{ height: 4, width: 560 * s1, background: GOLD, margin: '26px auto', borderRadius: 4, opacity: 0.9 }} />
        <div
          style={{
            fontFamily: 'Amiri, serif',
            fontWeight: 700,
            fontSize: 150,
            opacity: s2,
            transform: `scale(${0.9 + 0.1 * s2})`,
            backgroundImage: 'linear-gradient(90deg,#ffcf4d,#fff6d8,#ffcf4d)',
            backgroundSize: '200% 100%',
            backgroundPosition: `${shimmer}% 0`,
            WebkitBackgroundClip: 'text',
            backgroundClip: 'text',
            color: 'transparent',
            filter: 'drop-shadow(0 10px 30px rgba(0,0,0,0.9))',
          }}
        >
          {ch[1]}
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- main ---------------- */

export const Andalus: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const shots: Shot[] = D.shots;
  const segs: Seg[] = D.segments;
  const total = D.total as number;

  const fadeOut = interpolate(frame, [durationInFrames - 24, durationInFrames - 2], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  const fadeIn = interpolate(frame, [0, 12], [0, 1], { extrapolateRight: 'clamp' });

  const hook = segs.find((s) => s.id === 'A1');
  const stampOp = interpolate(frame, [0.6 * FPS, 1.2 * FPS, 13.5 * FPS, 14.5 * FPS], [0, 1, 1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });

  return (
    <AbsoluteFill style={{ backgroundColor: '#000' }}>
      <Fonts />

      {/* shots */}
      {shots.map((s, i) => {
        const from = Math.max(0, Math.round((s.start - 0.225) * FPS));
        const durFrames = Math.round((s.dur + 0.45) * FPS);
        return (
          <Sequence key={i} from={from} durationInFrames={durFrames}>
            <ShotView s={s} i={i} durFrames={durFrames} />
          </Sequence>
        );
      })}

      {/* readable gradients + vignette */}
      <Dust />
      <AbsoluteFill
        style={{
          background:
            'linear-gradient(to top, rgba(0,0,0,0.88) 0%, rgba(0,0,0,0.55) 20%, rgba(0,0,0,0.0) 46%), linear-gradient(to bottom, rgba(0,0,0,0.55) 0%, rgba(0,0,0,0.0) 22%)',
        }}
      />
      <AbsoluteFill style={{ background: 'radial-gradient(ellipse at center, rgba(0,0,0,0) 45%, rgba(0,0,0,0.42) 100%)' }} />

      {/* progress bar */}
      <div style={{ position: 'absolute', top: 0, left: 0, height: 8, width: `${(frame / (durationInFrames - 1)) * 100}%`, background: GOLD, opacity: 0.85 }} />

      {/* stamp */}
      <div style={{ position: 'absolute', top: 96, right: 60, opacity: stampOp, fontFamily: 'Amiri, serif', fontWeight: 700, fontSize: 64, color: GOLD, textShadow: '0 6px 22px rgba(0,0,0,0.9)' }}>
        {D.stamp}
      </div>

      {/* hook giant word */}
      {hook && (
        <Sequence from={Math.round(hook.start * FPS)} durationInFrames={Math.round((hook.end - hook.start) * FPS)}>
          <CaptionSeq seg={hook} big />
          <Flash />
        </Sequence>
      )}

      {/* captions + poems + cards */}
      {segs.map((seg, i) => {
        const from = Math.round(seg.start * FPS);
        const dur = Math.max(1, Math.round((seg.end - seg.start) * FPS));
        if (seg.type === 'say' && seg.id !== 'A1') {
          return (
            <Sequence key={`c${i}`} from={from} durationInFrames={dur}>
              <CaptionSeq seg={seg} />
            </Sequence>
          );
        }
        if (seg.type === 'poem') {
          return (
            <Sequence key={`p${i}`} from={from} durationInFrames={dur}>
              <PoemSeq seg={seg} />
            </Sequence>
          );
        }
        if (seg.type === 'pause' && seg.card) {
          const ch = (D.chapters as any)[seg.card];
          if (ch) {
            return (
              <Sequence key={`k${i}`} from={from} durationInFrames={dur}>
                <ChapterCard ch={ch} />
              </Sequence>
            );
          }
        }
        return null;
      })}

      {/* fade in / out */}
      <AbsoluteFill style={{ backgroundColor: '#000', opacity: Math.min(1 - fadeIn, 1 - fadeOut) }} />
    </AbsoluteFill>
  );
};
