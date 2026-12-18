import { Composition } from "remotion";
import { Reel } from "./Reel";
import { scene } from "./scene";

export const Root: React.FC = () => (
  <Composition
    id="Reel"
    component={Reel}
    durationInFrames={scene.total}
    fps={scene.fps}
    width={scene.width}
    height={scene.height}
  />
);
