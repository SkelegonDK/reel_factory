// Plays build/scene.json: the same moves as the Blender version, without the camera.
// This is the project's own copy; change it for motion the storyboard cannot describe.
import { Audio } from "@remotion/media";
import { AbsoluteFill, Easing, Img, interpolate, staticFile, useCurrentFrame } from "remotion";
import { type Beat, type Color, type Group, type Item, scene } from "./scene";

const OUT = Easing.bezier(0.23, 1, 0.32, 1);
const IN = Easing.bezier(0.5, 0, 0.75, 0);
const IN_OUT = Easing.bezier(0.45, 0, 0.55, 1);

const ENTER = 15;
const SECTION_RISE = 20;
const UNIT = Math.min(scene.width, scene.height) / 1080;
const RISE = Math.round(40 * UNIT);
const LIFT = Math.round(6 * UNIT);
const UNSPOKEN = 0.3;

const { fps, width, exit: EXIT } = scene;
const last = scene.frames[scene.frames.length - 1];

/** Eases from 0 to 1 over `duration` frames, starting at `start`. */
const ramp = (frame: number, start: number, duration: number, easing: (t: number) => number = Easing.linear) =>
  interpolate(frame, [start, start + duration], [0, 1], { easing, extrapolateLeft: "clamp", extrapolateRight: "clamp" });

const css = ([r, g, b, a]: Color) => `rgb(${r * 255} ${g * 255} ${b * 255} / ${a})`;

const ImageItem: React.FC<{ item: Extract<Item, { type: "image" }> }> = ({ item }) => {
  const frame = useCurrentFrame();
  // Each shot moves the zoomed picture from where the last one left it.
  const view = item.shots.reduce(
    (from, shot) => {
      const t = ramp(frame, shot.start, fps, IN_OUT);
      const size = 1 / shot.scale;
      const to = { x: shot.x * (1 - size), y: shot.y * (1 - size), size };
      return { x: from.x + (to.x - from.x) * t, y: from.y + (to.y - from.y) * t, size: from.size + (to.size - from.size) * t };
    },
    { x: 0, y: 0, size: 1 },
  );
  const { crop } = item;
  const w = item.w / (crop.w * view.size);
  const h = item.h / (crop.h * view.size);
  return (
    <div style={{ position: "absolute", left: item.x, top: item.y, width: item.w, height: item.h, borderRadius: item.radius, overflow: "hidden", opacity: item.opacity }}>
      <Img
        src={staticFile(item.file.slice(1))}
        style={{ position: "absolute", maxWidth: "none", width: w, height: h, left: -(crop.x + crop.w * view.x) * w, top: -(crop.y + crop.h * view.y) * h }}
      />
    </div>
  );
};

const TextItem: React.FC<{ item: Extract<Item, { type: "text" }> }> = ({ item }) => {
  const frame = useCurrentFrame();
  return item.runs.map((run) => {
    const spoken = run.start === undefined ? 1 : ramp(frame, run.start, 8, OUT);
    return (
      <span
        key={`${run.x} ${run.baseline}`}
        style={{
          position: "absolute",
          left: run.x,
          top: run.baseline - item.ascent,
          lineHeight: `${item.ascent + item.descent}px`,
          whiteSpace: "pre",
          fontFamily: item.font,
          fontSize: item.size,
          fontVariantLigatures: "none",
          letterSpacing: item.spacing,
          color: css(item.color),
          opacity: item.opacity * (UNSPOKEN + (1 - UNSPOKEN) * spoken),
          transform: `translateY(${LIFT * (1 - spoken)}px)`,
        }}
      >
        {run.text}
      </span>
    );
  });
};

const ItemView: React.FC<{ item: Item }> = ({ item }) => {
  if (item.type === "text") return <TextItem item={item} />;
  if (item.type === "image") return <ImageItem item={item} />;
  const style: React.CSSProperties = { position: "absolute", left: item.x, top: item.y, width: item.w, height: item.h, opacity: item.opacity };
  if (item.type === "shadow") return <div style={{ ...style, backgroundColor: css(item.color), filter: `blur(${item.sigma}px)` }} />;
  if (item.type === "ring") return <div style={{ ...style, boxSizing: "border-box", borderRadius: item.radius, border: `${item.border}px solid ${css(item.color)}` }} />;
  return <div style={{ ...style, borderRadius: item.radius, backgroundColor: css(item.color) }} />;
};

const GroupView: React.FC<{ group: Group; beat: Beat }> = ({ group, beat }) => {
  const frame = useCurrentFrame();
  const { motion, start, end, tilt } = group;
  const leaves = beat !== last;
  if (frame < start || (leaves && frame >= end + EXIT)) return null;

  const enter = ramp(frame, start, motion.startsWith("slide") ? fps : ENTER, OUT);
  const exit = leaves && !group.continues ? ramp(frame, end, EXIT, IN) : 0;
  const x = { "slide-left": width, "slide-right": -width }[motion as string] ?? 0;
  const y = (motion === "rise" ? RISE * (1 - enter) : 0) - (RISE / 2) * exit;
  const scale = motion === "pop" ? 0.9 + 0.1 * enter : 1;
  const drift = ramp(frame, start, beat.end - start, IN_OUT);
  const shown = start === 0 ? 1 : group.continued ? ramp(frame, start, EXIT) : motion === "none" ? 1 : ramp(frame, start, ENTER, OUT);
  const gone = leaves && !group.continues ? ramp(frame, end, EXIT) : 0;
  return (
    <AbsoluteFill
      style={{
        opacity: shown - gone,
        transformOrigin: `${group.x + group.w / 2}px ${group.y + group.h / 2}px`,
        transform: `translate(${x * (1 - enter)}px, ${y}px) scale(${scale}) perspective(${2 * width}px) rotateX(${-tilt * (0.3 - 0.45 * drift)}deg) rotateY(${tilt * (-1 + 1.6 * drift)}deg)`,
      }}
    >
      {group.items.map((item, i) => (
        <ItemView key={i} item={item} />
      ))}
    </AbsoluteFill>
  );
};

const Background: React.FC<{ beat: Beat }> = ({ beat }) => {
  const frame = useCurrentFrame();
  if (frame < beat.start) return null;
  const { transition, start } = beat;
  return (
    <AbsoluteFill
      style={{
        backgroundColor: css(beat.background),
        opacity: start && transition === "fade" ? ramp(frame, start, ENTER) : 1,
        transform: start && transition === "rise" ? `translateY(${100 * (1 - ramp(frame, start, SECTION_RISE, OUT))}%)` : undefined,
      }}
    />
  );
};

export const Reel: React.FC = () => (
  <AbsoluteFill>
    <Audio src={staticFile("build/mix.wav")} />
    {scene.frames.map((beat) => (
      <Background key={beat.id} beat={beat} />
    ))}
    {scene.frames.map((beat) =>
      beat.groups.map((group, i) => <GroupView key={`${beat.id} ${i}`} group={group} beat={beat} />),
    )}
  </AbsoluteFill>
);
