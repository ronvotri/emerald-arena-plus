"use strict";
// Applies the published BPS patch to the visitor's own ROM, entirely in the page.

// The page's language picks the messages; anything missing here stays Vietnamese.
const ENGLISH = {
  "File .zip bị hỏng.":
    "This .zip file is damaged.",
  "Hãy giải nén rồi thả file .gba vào.":
    "Unzip it and drop the .gba file here.",
  "Không tìm thấy file .gba trong file .zip này.":
    "There is no .gba file in this .zip.",
  "Đây không phải ROM Game Boy Advance.":
    "This is not a Game Boy Advance ROM.",
  "Hãy chọn file .gba, hoặc file .zip chứa nó.":
    "Choose a .gba file, or a .zip that holds one.",
  "ROM Emerald này đã được vá rồi.":
    "This Emerald ROM is already patched.",
  "Cần bản gốc chưa chỉnh sửa, dung lượng 16 MB. Đừng vá chồng lên bản cũ.":
    "Use the unmodified 16 MB original, not an older patched game.",
  "ROM Emerald này đã bị chỉnh sửa hoặc bị lỗi.":
    "This Emerald ROM is modified or damaged.",
  "Cần bản USA/Europe gốc, chưa vá, chưa Việt hóa.":
    "Use an unmodified USA/Europe version.",
  "Đây là Pokémon Emerald của vùng khác.":
    "This is Pokémon Emerald from another region.",
  "Bản vá chỉ dùng cho bản USA/Europe tiếng Anh.":
    "The patch only fits the English USA/Europe version.",
  "Đây không phải Pokémon Emerald.":
    "This is not Pokémon Emerald.",
  "Đang đọc file…":
    "Reading the file…",
  "File này quá lớn để là ROM GBA.":
    "This file is too large to be a GBA ROM.",
  "Không tải được bản vá.":
    "The patch could not be downloaded.",
  "Kiểm tra mạng rồi tải lại trang.":
    "Check your connection and reload the page.",
  "Kiểm tra mạng rồi chọn lại file.":
    "Check your connection and choose the file again.",
  "ROM đúng rồi. Đang tải bản vá…":
    "The ROM is right. Downloading the patch…",
  "Đang vá…":
    "Patching…",
  "Vá không thành công.":
    "Patching failed.",
  "Hãy tải lại trang và thử lần nữa, hoặc báo lỗi cho nhóm.":
    "Reload the page and try again, or report a bug.",
  "Xong! Game của bạn đã sẵn sàng.":
    "Done! Your game is ready.",
  "Có lỗi khi xử lý file này.":
    "Something went wrong with this file.",
  "Hãy thử lại bằng Chrome, Edge, Firefox hoặc Safari bản mới.":
    "Try again in a recent Chrome, Edge, Firefox or Safari.",
};
const say = (text) => (document.documentElement.lang === "en" && ENGLISH[text]) || text;

const $ = (id) => document.getElementById(id);
const hex = (buffer) => Array.from(new Uint8Array(buffer), (b) => b.toString(16).padStart(2, "0")).join("");
const digest = async (algorithm, bytes) => hex(await crypto.subtle.digest(algorithm, bytes));
const inflate = async (bytes, format) =>
  new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream(format))).arrayBuffer());

class UserError extends Error {
  constructor(message, detail) { super(message); this.detail = detail; }
}

function show(message, detail = "", { bad = false, busy = false } = {}) {
  $("drop").hidden = true;
  $("status").hidden = false;
  $("status").classList.toggle("bad", bad);
  $("message").textContent = say(message);
  $("detail").textContent = say(detail);
  $("bar").hidden = !busy;
  $("save").hidden = true;
  $("again").hidden = busy;
}

function reset() {
  if ($("save").href) URL.revokeObjectURL($("save").href);
  $("save").removeAttribute("href");
  $("status").hidden = true;
  $("drop").hidden = false;
  $("file").value = "";
  $("file").focus();
}

// First .gba entry of a ZIP, read through its central directory.
async function unzip(bytes) {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  let end = bytes.length - 22;
  while (end >= 0 && view.getUint32(end, true) !== 0x06054b50) end--;
  if (end < 0) throw new UserError("File .zip bị hỏng.", "Hãy giải nén rồi thả file .gba vào.");
  let at = view.getUint32(end + 16, true);
  for (let n = view.getUint16(end + 10, true); n > 0; n--) {
    const method = view.getUint16(at + 10, true), size = view.getUint32(at + 20, true);
    const nameLength = view.getUint16(at + 28, true), local = view.getUint32(at + 42, true);
    const name = new TextDecoder().decode(bytes.subarray(at + 46, at + 46 + nameLength));
    if (/\.gba$/i.test(name)) {
      const start = local + 30 + view.getUint16(local + 26, true) + view.getUint16(local + 28, true);
      const data = bytes.subarray(start, start + size);
      if (method === 0) return data;
      if (method === 8) return inflate(data, "deflate-raw");
      break;
    }
    at += 46 + nameLength + view.getUint16(at + 30, true) + view.getUint16(at + 32, true);
  }
  throw new UserError("Không tìm thấy file .gba trong file .zip này.", "Hãy giải nén rồi thả file .gba vào.");
}

function explainWrongRom(rom, info) {
  const text = (from, to) => String.fromCharCode(...rom.subarray(from, to)).replace(/[^\x20-\x7e]/g, "").trim();
  const title = text(0xa0, 0xac), code = text(0xac, 0xb0);
  if (rom.length < 0x100000 || rom[0xb2] !== 0x96)
    return new UserError("Đây không phải ROM Game Boy Advance.", "Hãy chọn file .gba, hoặc file .zip chứa nó.");
  if (code === "BPEE")
    return rom.length > info.sourceSize
      ? new UserError("ROM Emerald này đã được vá rồi.", "Cần bản gốc chưa chỉnh sửa, dung lượng 16 MB. Đừng vá chồng lên bản cũ.")
      : new UserError("ROM Emerald này đã bị chỉnh sửa hoặc bị lỗi.", "Cần bản USA/Europe gốc, chưa vá, chưa Việt hóa.");
  if (code.startsWith("BPE"))
    return new UserError("Đây là Pokémon Emerald của vùng khác.", "Bản vá chỉ dùng cho bản USA/Europe tiếng Anh.");
  return new UserError("Đây không phải Pokémon Emerald.", `"${title}" (${code})`);
}

function applyBps(source, patch) {
  let at = 4;
  const number = () => {
    let value = 0, shift = 1;
    for (;;) {
      const x = patch[at++];
      value += (x & 0x7f) * shift;
      if (x & 0x80) return value;
      shift *= 128;
      value += shift;
    }
  };
  const signed = () => { const n = number(); return n % 2 ? -Math.floor(n / 2) : n / 2; };
  if (number() !== source.length) throw new Error("source size");
  const target = new Uint8Array(number());
  const metadata = number(); // read first: number() moves `at`
  at += metadata;
  let out = 0, fromSource = 0, fromTarget = 0;
  while (at < patch.length - 12) {
    const data = number(), length = Math.floor(data / 4) + 1;
    switch (data % 4) {
      case 0: target.set(source.subarray(out, out + length), out); break;
      case 1: target.set(patch.subarray(at, at + length), out); at += length; break;
      case 2: fromSource += signed(); target.set(source.subarray(fromSource, fromSource + length), out); fromSource += length; break;
      case 3: // may overlap what it is writing, so byte by byte
        fromTarget += signed();
        for (let i = 0; i < length; i++) target[out + i] = target[fromTarget++];
        break;
    }
    out += length;
  }
  return target;
}

const infoReady = fetch("patch.json", { cache: "no-cache" }).then((r) => {
  if (!r.ok) throw new Error("patch.json " + r.status);
  return r.json();
});
infoReady.then((info) => { $("version").textContent = info.version; }, () => {});

let patchReady;
function loadPatch(info) {
  patchReady ??= (async () => {
    const response = await fetch(info.file);
    if (!response.ok) throw new Error("patch " + response.status);
    let bytes = new Uint8Array(await response.arrayBuffer());
    if (bytes[0] === 0x1f && bytes[1] === 0x8b) bytes = await inflate(bytes, "gzip"); // unless the server already did
    if (await digest("SHA-256", bytes) !== info.patchSha256) throw new Error("patch digest");
    return bytes;
  })().catch((error) => { patchReady = undefined; throw error; });
  return patchReady;
}

async function patch(file) {
  try {
    show("Đang đọc file…", file.name, { busy: true });
    if (file.size > 64 * 1024 * 1024) throw new UserError("File này quá lớn để là ROM GBA.", file.name);
    let rom = new Uint8Array(await file.arrayBuffer());
    if (rom[0] === 0x50 && rom[1] === 0x4b && rom[2] === 3 && rom[3] === 4) rom = await unzip(rom);
    let info;
    try { info = await infoReady; } catch { throw new UserError("Không tải được bản vá.", "Kiểm tra mạng rồi tải lại trang."); }
    if (rom.length !== info.sourceSize || await digest("SHA-1", rom) !== info.sourceSha1) throw explainWrongRom(rom, info);

    show("ROM đúng rồi. Đang tải bản vá…", `${Math.round(info.downloadSize / 1e6)} MB`, { busy: true });
    let bps;
    try { bps = await loadPatch(info); } catch { throw new UserError("Không tải được bản vá.", "Kiểm tra mạng rồi chọn lại file."); }
    show("Đang vá…", "", { busy: true });
    await new Promise((done) => setTimeout(done, 30)); // let the message paint
    const game = applyBps(rom, bps);
    if (await digest("SHA-256", game) !== info.targetSha256)
      throw new UserError("Vá không thành công.", "Hãy tải lại trang và thử lần nữa, hoặc báo lỗi cho nhóm.");

    const name = info.saveAs; // the same for every version, so saves carry over
    show("Xong! Game của bạn đã sẵn sàng.", `${name}, 32 MB`);
    $("save").href = URL.createObjectURL(new Blob([game], { type: "application/octet-stream" }));
    $("save").download = name;
    $("save").hidden = false;
    $("save").focus();
  } catch (error) {
    if (error instanceof UserError) return show(error.message, error.detail, { bad: true });
    console.error(error);
    show("Có lỗi khi xử lý file này.", "Hãy thử lại bằng Chrome, Edge, Firefox hoặc Safari bản mới.", { bad: true });
  }
}

$("file").addEventListener("change", (event) => { if (event.target.files[0]) patch(event.target.files[0]); });
$("again").addEventListener("click", reset);
// Accept a drop anywhere, so a near miss does not make the browser open the file.
for (const type of ["dragenter", "dragover"]) addEventListener(type, (e) => { e.preventDefault(); $("drop").classList.add("over"); });
addEventListener("dragleave", (e) => { if (!e.relatedTarget) $("drop").classList.remove("over"); });
addEventListener("drop", (e) => {
  e.preventDefault();
  $("drop").classList.remove("over");
  if (!$("bar").hidden) return; // busy
  if (e.dataTransfer.files[0]) patch(e.dataTransfer.files[0]);
});
