import fs from 'node:fs';
const [,, wasmFile, vecFile] = process.argv;
const buf = fs.readFileSync(wasmFile);
const vecs = JSON.parse(fs.readFileSync(vecFile, 'utf8'));
const { instance } = await WebAssembly.instantiate(buf, {});
const exp = instance.exports;
const out = vecs.map(([op, a, b, c, d, e]) => {
  if (op === 0) return exp.pantographia_wormhole_w_q10(a, b, c, d, e);
  if (op === 1) return exp.pantographia_budget_reserve_ok(a, b, c, d);
  return exp.pantographia_eig_score_q10(a, b, c, d);
});
console.log(JSON.stringify(out));
