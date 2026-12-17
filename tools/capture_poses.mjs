// The game's poses for the Blender cloth tools (sew.py pose.json, finish_cloth.py --poses): every bone's world matrix
// (three.js, y up, column by column) at rest and in the game's clips, read from the look-dev page.
//
//   node tools/capture_poses.mjs <id> <out.json> [--port 8791] [--bare]
// Keys: <clip>:<t> for every standing clip and sittable_<clip>:<t> for the seated ones (on the seated build), eight times
// each; sittable:0 (the table clip's first frame, as the wedding seats her) comes first, as sew.py's seated pose. stand=idle:0 names the standing one.
import fs from "node:fs";
import { launch } from "./cdp.mjs";

const argv = process.argv.slice(2), opt = (n, d) => { const i = argv.indexOf("--" + n); return i >= 0 ? argv[i + 1] : d; };
const [ID, OUT] = argv.filter((a, i) => !a.startsWith("--") && argv[i - 1] !== "--port");
const PORT = opt("port", 8791), BARE = argv.includes("--bare") ? "&bare=1" : "";
const grab = () => `(() => { const L = window.__look, out = {}; L.person.root.updateMatrixWorld(true);
  L.person.root.traverse(o => { if (o.isBone && /^(Bip01|DEF-)/.test(o.name)) out[o.name] = Array.from(o.matrixWorld.elements); }); return out; })()`;
const restGrab = () => `(() => { const L = window.__look; L.person.mixer.stopAllAction();
  L.person.root.traverse(o => { if (o.isSkinnedMesh) o.skeleton.pose(); }); return ${grab()}; })()`;
const at = (anim, t) => `(() => { const L = window.__look; L.pose(${JSON.stringify(anim)}, ${t}); return ${grab()}; })()`;

const b = await launch({width: 640, height: 480, log: false});
const res = {rest: null, poses: {}};
try {
  // standing clips, then the rest pose, on the standing build
  await b.goto(`http://localhost:${PORT}/play/lookdev.html?id=${ID}${BARE}`); await b.until("window.__look?.ready");
  const dur = await b.eval(`(() => { const c = window.__look.person.clips, o = {}; for (const k in c) if (c[k]) o[k] = c[k].duration; return o; })()`);
  const N = 8; // (each clip at eight even times: the cloth tools keep the cloth out of the arms' way in every one)
  for (const [k, d] of Object.entries(dur)) {
    if (k.startsWith("sit")) continue;
    for (let i = 0; i < N; i++) { const t = +(i / N * d).toFixed(3); res.poses[`${k}:${t}`] = await b.eval(at(k, t)); }
  }
  res.rest = await b.eval(restGrab());
  // the seated clip on the seated build, measured against that page's own rest pose (the stool may move the root)
  await b.goto(`http://localhost:${PORT}/play/lookdev.html?id=${ID}${BARE}&seated=1`); await b.until("window.__look?.ready");
  const sitRest = await b.eval(restGrab());
  // carried into the standing page's frame: seated = rest_standing * rest_seated^-1 * seated (per bone, the root's move)
  const m = a => a, mul = (A, B) => { const C = new Array(16).fill(0); for (let r = 0; r < 4; r++) for (let c = 0; c < 4; c++) for (let k = 0; k < 4; k++) C[c * 4 + r] += A[k * 4 + r] * B[c * 4 + k]; return C; };
  const inv = M => { // rigid inverse (rotation + translation)
    const R = [M[0], M[1], M[2], M[4], M[5], M[6], M[8], M[9], M[10]], t = [M[12], M[13], M[14]];
    const I = [R[0], R[3], R[6], 0, R[1], R[4], R[7], 0, R[2], R[5], R[8], 0, 0, 0, 0, 1];
    I[12] = -(I[0] * t[0] + I[4] * t[1] + I[8] * t[2]); I[13] = -(I[1] * t[0] + I[5] * t[1] + I[9] * t[2]); I[14] = -(I[2] * t[0] + I[6] * t[1] + I[10] * t[2]); return I; };
  const root = mul(res.rest.Bip01_Pelvis, inv(sitRest.Bip01_Pelvis));
  const carry = P => { const o = {}; for (const [n, M] of Object.entries(P)) o[n] = mul(root, m(M)); return o; };
  res.poses["sittable:0"] = carry(await b.eval(at("sittable", 0))); // (first: sew.py's seated pose: the table clip, hands on the table, as the wedding seats her)
  for (const [k, d] of Object.entries(dur)) {
    if (!k.startsWith("sit")) continue;
    for (let i = 0; i < N; i++) { const t = +(i / N * d).toFixed(3); res.poses[`sittable_${k}:${t}`] = carry(await b.eval(at(k, t))); }
  }
} finally { await b.close(); }
fs.writeFileSync(OUT, JSON.stringify(res));
console.log("poses", Object.keys(res.poses).join(" "), "bones", Object.keys(res.rest).length, "->", OUT);
