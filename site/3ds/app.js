"use strict";
// Page for the Nintendo 3DS versions. builds.json lists what can be built.

const TEXT = {
  vi: {
    reading: "Đang đọc ROM…", wrong: "ROM này không dùng được.",
    wrongMore: "Cần Pokémon Emerald (USA/Europe) gốc, chưa vá, chưa Việt hóa, dung lượng 16 MB.",
    nozip: "Hãy giải nén rồi thả file .gba vào.",
    download: "Đang tải phần máy…", rom: "Đang kiểm tra ROM…", data: "Đang lấy dữ liệu từ ROM của bạn…",
    scenery: "Đang dựng cảnh 3D…", verify: "Đang kiểm tra lại…", zip: "Đang đóng gói…",
    wait: "Thường mất khoảng một phút, máy yếu sẽ lâu hơn. Đừng đóng trang này.",
    done: "Xong! Giải nén file này ra gốc thẻ SD.", failed: "Tạo game không thành công.",
    retry: "Tải lại trang rồi thử lần nữa bằng Chrome, Edge hoặc Firefox trên máy tính.",
    network: "Không tải được dữ liệu. Kiểm tra mạng rồi thử lại.",
  },
  en: {
    reading: "Reading the ROM…", wrong: "This ROM cannot be used.",
    wrongMore: "Use an unmodified, unpatched 16 MB Pokémon Emerald (USA/Europe).",
    nozip: "Unzip it and drop the .gba file here.",
    download: "Downloading the program…", rom: "Checking the ROM…", data: "Reading the data from your ROM…",
    scenery: "Preparing the 3D scenery…", verify: "Checking the result…", zip: "Packing…",
    wait: "Usually about a minute, longer on slow computers. Keep this page open.",
    done: "Done! Extract this file to the root of your SD card.", failed: "The game could not be built.",
    retry: "Reload the page and try again in Chrome, Edge or Firefox on a computer.",
    network: "The data could not be downloaded. Check your connection and try again.",
  },
};
const ROM_SHA1 = "f3ae088181bf583e55daf962a92bb46f4f1d07b7";
const $ = (id) => document.getElementById(id);
const game = document.body.dataset.game;
let lang = "vi", busy = false;
const say = (key) => TEXT[lang][key] ?? key;

function setLanguage(value) {
  lang = value;
  document.documentElement.lang = value;
  for (const input of document.querySelectorAll("input[name=lang]")) input.checked = input.value === value;
  history.replaceState(null, "", value === "vi" ? location.pathname : "#en");
}

function show(message, detail = "", { bad = false, progress = null } = {}) {
  $("drop").hidden = true;
  $("status").hidden = false;
  $("status").classList.toggle("bad", bad);
  $("message").textContent = message;
  $("detail").textContent = detail;
  $("bar").hidden = progress === null;
  if (progress !== null) $("bar").value = progress * 100;
  $("save").hidden = true;
  $("again").hidden = progress !== null;
}

function setBusy(value) {
  busy = value;
  for (const input of document.querySelectorAll("input[name=lang]")) input.disabled = value;
}

function reset() {
  if ($("save").href) URL.revokeObjectURL($("save").href);
  $("save").removeAttribute("href");
  $("status").hidden = true;
  $("drop").hidden = false;
  $("file").value = "";
}

async function gbaFromZip(bytes) {
  const view = new DataView(bytes.buffer);
  let end = bytes.length - 22;
  while (end >= 0 && view.getUint32(end, true) !== 0x06054b50) end--;
  if (end < 0) return null;
  let at = view.getUint32(end + 16, true);
  for (let n = view.getUint16(end + 10, true); n > 0; n--) {
    const method = view.getUint16(at + 10, true), size = view.getUint32(at + 20, true);
    const nameLength = view.getUint16(at + 28, true), local = view.getUint32(at + 42, true);
    if (/\.gba$/i.test(new TextDecoder().decode(bytes.subarray(at + 46, at + 46 + nameLength)))) {
      const start = local + 30 + view.getUint16(local + 26, true) + view.getUint16(local + 28, true);
      const data = bytes.slice(start, start + size);
      if (method === 0) return data;
      return new Uint8Array(await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).arrayBuffer());
    }
    at += 46 + nameLength + view.getUint16(at + 30, true) + view.getUint16(at + 32, true);
  }
  return null;
}

const CRC = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
function crc32(bytes) {
  let c = 0xffffffff;
  for (let i = 0; i < bytes.length; i++) c = CRC[(c ^ bytes[i]) & 255] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

// A stored (uncompressed) ZIP: the pack is compressed already.
function makeZip(files) {
  const parts = [], central = [];
  let offset = 0;
  for (const [name, data] of files) {
    const path = new TextEncoder().encode(name), crc = crc32(data);
    const head = (signature, extra) => {
      const v = new DataView(new ArrayBuffer(signature === 0x04034b50 ? 30 : 46));
      let p = 0;
      const u16 = (x) => { v.setUint16(p, x, true); p += 2; }, u32 = (x) => { v.setUint32(p, x, true); p += 4; };
      u32(signature); if (extra) u16(20);
      u16(20); u16(0x0800); u16(0); u16(0); u16(0x5c21); u32(crc); u32(data.length); u32(data.length); u16(path.length); u16(0);
      if (extra) { u16(0); u16(0); u16(0); u32(0); u32(offset); }
      return v.buffer;
    };
    parts.push(head(0x04034b50, false), path, data);
    central.push(head(0x02014b50, true), path);
    offset += 30 + path.length + data.length;
  }
  const size = central.reduce((n, b) => n + (b.byteLength ?? b.length), 0), end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true); end.setUint16(8, files.length, true); end.setUint16(10, files.length, true);
  end.setUint32(12, size, true); end.setUint32(16, offset, true);
  return new Blob([...parts, ...central, end.buffer], { type: "application/zip" });
}

const buildsReady = fetch("../3ds/builds.json", { cache: "no-cache" }).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); });
buildsReady.then((b) => { $("version").textContent = b.version; }, () => {});

async function build(file) {
  setBusy(true);
  const fail = (message, detail) => { setBusy(false); show(message, detail, { bad: true }); };
  try {
    show(say("reading"), file.name, { progress: 0 });
    if (file.size > 64 * 1024 * 1024) return fail(say("wrong"), say("wrongMore"));
    let rom = new Uint8Array(await file.arrayBuffer());
    if (rom[0] === 0x50 && rom[1] === 0x4b) rom = await gbaFromZip(rom);
    if (!rom) return fail(say("wrong"), say("nozip"));
    const sha = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-1", rom)), (b) => b.toString(16).padStart(2, "0")).join("");
    if (sha !== ROM_SHA1) return fail(say("wrong"), say("wrongMore"));
    let builds;
    try { builds = await buildsReady; } catch { return fail(say("network"), ""); }
    const variant = builds.games[game], absolute = (f) => ({ ...f, path: new URL("../3ds/" + f.path, location.href).href });
    const worker = new Worker("../3ds/worker.js", { type: "module" });
    worker.onerror = (e) => { worker.terminate(); fail(say("network"), e.message ?? ""); };
    worker.onmessage = ({ data }) => {
      if (data.type === "progress") {
        const f = data.stage === "download" ? data.fraction * 0.3 : 0.3 + data.fraction * 0.68;
        return show(say(data.stage), say("wait"), { progress: f });
      }
      worker.terminate();
      if (data.type === "error") {
        console.error(data.code, data.message);
        return fail(say("failed"), `${say("retry")} (${data.code})`);
      }
      show(say("zip"), "", { progress: 0.99 });
      setTimeout(async () => {
        const names = [variant.program + ".3dsx", variant.program + ".smdh", "emerald3ds.pak"];
        const files = data.files.map((bytes, i) => [`3ds/${variant.folder}/${names[i]}`, bytes]);
        // The HOME Menu shortcut: FBI installs it from the card. It starts the .3dsx above.
        try {
          const r = await fetch(`../3ds/cia/${variant.program}-${lang}.cia`, { cache: "no-cache" });
          if (!r.ok) throw new Error(r.status);
          files.push([`cias/${variant.program}.cia`, new Uint8Array(await r.arrayBuffer())]);
        } catch (error) {
          console.error(error);
          return fail(say("network"), "");
        }
        const zip = makeZip(files);
        const name = variant[lang].saveAs;
        show(say("done"), `${name}, ${Math.round(zip.size / 1e6)} MB`);
        $("save").href = URL.createObjectURL(zip);
        $("save").download = name;
        $("save").hidden = false;
        $("save").focus();
        setBusy(false);
      }, 30);
    };
    worker.postMessage({ rom: rom.buffer, builder: absolute(builds.builder), game: absolute(variant[lang]) }, [rom.buffer]);
  } catch (error) {
    console.error(error);
    fail(say("failed"), say("retry"));
  }
}

for (const input of document.querySelectorAll("input[name=lang]"))
  input.addEventListener("change", () => { setLanguage(input.value); if (!busy) reset(); });
$("file").addEventListener("change", (e) => { if (e.target.files[0]) build(e.target.files[0]); });
$("again").addEventListener("click", reset);
for (const type of ["dragenter", "dragover"]) addEventListener(type, (e) => { e.preventDefault(); $("drop").classList.add("over"); });
addEventListener("dragleave", (e) => { if (!e.relatedTarget) $("drop").classList.remove("over"); });
addEventListener("drop", (e) => {
  e.preventDefault();
  $("drop").classList.remove("over");
  if (!busy && e.dataTransfer.files[0]) build(e.dataTransfer.files[0]);
});
setLanguage(location.hash === "#en" ? "en" : "vi");
