// Builds bouquets off the main thread so the page keeps spinning smoothly.
import { buildScene } from "./geometry.js";

self.onmessage = (e) => {
  const { id, design } = e.data;
  try {
    const sc = buildScene(design);
    const m = sc.mesh;
    self.postMessage({ id, scene: sc }, [m.V.buffer, m.I.buffer, m.S.buffer]);
  } catch (err) {
    self.postMessage({ id, error: String(err) });
  }
};
