// Renders QA stills of one ad at the given seconds (one bundle, many frames).
//   node stills.mjs hearth 1.0 5.0 7.3 ...   -> ../previews/stills/<id>_<t>.jpg
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import fs from "node:fs";
import path from "node:path";

const [id, ...times] = process.argv.slice(2);
const props = JSON.parse(fs.readFileSync(`props/${id}.json`, "utf8"));
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts"), publicDir: path.resolve("public") });
const composition = await selectComposition({ serveUrl, id: "ZorevAd", inputProps: props });
fs.mkdirSync("../previews/stills", { recursive: true });
for (const t of times) {
  const frame = Math.min(composition.durationInFrames - 1, Math.round(parseFloat(t) * 30));
  const output = `../previews/stills/${id}_${String(t).padStart(5, "0")}.jpg`;
  await renderStill({ serveUrl, composition, inputProps: props, frame, output, imageFormat: "jpeg", jpegQuality: 85 });
  console.log(output);
}
