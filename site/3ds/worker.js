// Builds the game data from the visitor's ROM with Emerald 3DS's own builder
// (Python, run by Pyodide), away from the page so that it stays responsive.
// The ROM never leaves this worker.
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

const post = (type, data = {}, transfer = []) => postMessage({ type, ...data }, transfer);

async function fetchChecked(file, onProgress) {
  const response = await fetch(file.path);
  if (!response.ok) throw new Error(`${file.path}: ${response.status}`);
  const reader = response.body.getReader(), bytes = new Uint8Array(file.size);
  let at = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    if (at + value.length > bytes.length) throw new Error(`${file.path}: too long`);
    bytes.set(value, at);
    onProgress((at += value.length));
  }
  const hash = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)), (b) => b.toString(16).padStart(2, "0")).join("");
  if (at !== file.size || hash !== file.sha256) throw new Error(`${file.path}: checksum`);
  return bytes;
}

onmessage = async ({ data: { rom, builder, game } }) => {
  try {
    const got = [0, 0], total = builder.size + game.size;
    const report = (i) => (n) => { got[i] = n; post("progress", { stage: "download", fraction: (got[0] + got[1]) / total }); };
    const [pyodide, builderZip, gameZip] = await Promise.all([
      loadPyodide().then(async (py) => { await py.loadPackage("pillow"); return py; }),
      fetchChecked(builder, report(0)), fetchChecked(game, report(1))]);
    const fs = pyodide.FS;
    pyodide.unpackArchive(builderZip, "zip", { extractDir: "/builder" });
    pyodide.unpackArchive(gameZip, "zip", { extractDir: "/payload" });
    fs.mkdirTree("/rom"); fs.mkdirTree("/out");
    fs.writeFile("/rom/rom.gba", new Uint8Array(rom));
    pyodide.globals.set("report", (stage, fraction) => post("progress", { stage, fraction }));
    const result = JSON.parse(await pyodide.runPythonAsync(`
import sys
sys.path.insert(0, "/builder")
from emerald3ds_builder.web import run_web_build
run_web_build("/rom/rom.gba", "/payload", "/out/emerald3ds.pak", lambda stage, fraction, message: report(stage, fraction))
`));
    if (!result.ok) return post("error", { code: result.error.code, message: `${result.error.message} ${result.error.hint}` });
    const files = ["/payload/Emerald3DS.3dsx", "/payload/Emerald3DS.smdh", "/out/emerald3ds.pak"].map((p) => fs.readFile(p));
    post("done", { files }, files.map((f) => f.buffer));
  } catch (error) {
    post("error", { code: "internal", message: String(error) });
  }
};
