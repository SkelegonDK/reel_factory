// The storyboard as reel.py measured it: every position is in frame pixels,
// every time in frames.
import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";
import data from "../../build/scene.json";

export type Color = number[];
type Box = { x: number; y: number; w: number; h: number; opacity: number };

export type Item =
  | (Box & { type: "box"; radius: number; color: Color })
  | (Box & { type: "ring"; radius: number; border: number; color: Color })
  | (Box & { type: "shadow"; sigma: number; color: Color })
  | (Box & {
      type: "image";
      file: string;
      radius: number;
      crop: { x: number; y: number; w: number; h: number };
      shots: { start: number; scale: number; x: number; y: number }[];
    })
  | {
      type: "text";
      font: string;
      size: number;
      ascent: number;
      descent: number;
      spacing: number;
      color: Color;
      opacity: number;
      runs: { text: string; x: number; baseline: number; start?: number }[];
    };

export type Group = {
  name: string;
  motion: "none" | "fade" | "rise" | "pop" | "slide-left" | "slide-right";
  tilt: number;
  x: number;
  y: number;
  w: number;
  h: number;
  start: number;
  end: number;
  continues?: boolean;
  continued?: boolean;
  items: Item[];
};

export type Beat = {
  id: string;
  start: number;
  end: number;
  transition: "rise" | "fade" | "cut";
  background: Color;
  groups: Group[];
};

export const scene = data as unknown as {
  fps: number;
  total: number;
  width: number;
  height: number;
  exit: number;
  fonts: Record<string, { file: string }>;
  frames: Beat[];
};

for (const [family, { file }] of Object.entries(scene.fonts))
  loadFont({ family, url: staticFile(file) });
