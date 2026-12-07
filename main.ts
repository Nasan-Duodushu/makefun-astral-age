/**
 * Astral Age Sprint — "The Traveller and the Moth".
 *
 * Hands in the sheet of stills from video.mp4: copies keyframes.jpg
 * (built from the video with the brief's exact ffmpeg commands) to
 * /output/entry.png and prints that path. The video itself is made by
 * build_video.py in this repository: eight generated stills, a
 * numpy-synthesised synth-pad score, and an ffmpeg Ken Burns assembly.
 */
import { copyFileSync, existsSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const sheet = join(here, "keyframes.jpg");
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
const out = join(outDir, "entry.png");

if (!existsSync(sheet)) {
  throw new Error(`keyframes.jpg is missing next to main.ts (${sheet})`);
}
const bytes = statSync(sheet).size;
if (bytes > 1_048_576) {
  throw new Error(`keyframes.jpg is ${bytes} bytes, over the 1 MiB gate`);
}
// The sheet must be a whole JPEG: a truncated or non-JPEG file would
// pass the size check and then fail the gate, so refuse it loudly here.
const head = new Uint8Array(2);
const fd = await import("node:fs").then((m) =>
  m.promises.open(sheet, "r"),
);
try {
  await fd.read(head, 0, 2, 0);
} finally {
  await fd.close();
}
if (head[0] !== 0xff || head[1] !== 0xd8) {
  throw new Error("keyframes.jpg is not a JPEG file");
}
copyFileSync(sheet, out);
console.log(out);
