// AEROFILE — Privacy-First Browser-Side Processing (Web Worker + Canvas/OffscreenCanvas)
// Handles local magic-byte detection, zero-upload image conversion/tools, and non-blocking data tools.

export interface LocalFormatInfo {
  declaredExt: string;
  detectedFormat: string;
  signatureFormat: string | null;
  mismatchedExtension: boolean;
  category: "image" | "document" | "spreadsheet" | "presentation" | "archive" | "audio" | "video" | "text" | "unknown";
  mimeType: string;
  canProcessLocally: boolean;
  warnings: string[];
}

const LOCAL_IMAGE_INPUTS = new Set(["png", "jpg", "jpeg", "webp", "bmp", "gif", "ico", "svg"]);
const LOCAL_IMAGE_OUTPUTS = new Set(["png", "jpg", "webp"]);
const LOCAL_DATA_INPUTS = new Set(["json", "csv", "tsv", "md", "html"]);

export async function inspectLocalFile(file: File): Promise<LocalFormatInfo> {
  const ext = (file.name.split(".").pop() || "").toLowerCase();
  const buf = new Uint8Array(await file.slice(0, 512).arrayBuffer());

  let sig: string | null = null;
  if (buf[0] === 0x25 && buf[1] === 0x50 && buf[2] === 0x44 && buf[3] === 0x46) sig = "pdf";
  else if (buf[0] === 0x89 && buf[1] === 0x50 && buf[2] === 0x4e && buf[3] === 0x47) sig = "png";
  else if (buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff) sig = "jpg";
  else if (buf[0] === 0x52 && buf[1] === 0x49 && buf[2] === 0x46 && buf[3] === 0x46 && buf[8] === 0x57 && buf[9] === 0x45) sig = "webp";
  else if (buf[0] === 0x42 && buf[1] === 0x4d) sig = "bmp";
  else if (buf[0] === 0x47 && buf[1] === 0x49 && buf[2] === 0x46) sig = "gif";
  else if (buf[0] === 0x00 && buf[1] === 0x00 && buf[2] === 0x01 && buf[3] === 0x00) sig = "ico";
  else if (buf[0] === 0x1f && buf[1] === 0x8b) sig = "gz";
  else if (buf[0] === 0x50 && buf[1] === 0x4b && buf[2] === 0x03 && buf[3] === 0x04) sig = "zip";
  else if (buf.length >= 262 && buf[257] === 0x75 && buf[258] === 0x73 && buf[259] === 0x74 && buf[260] === 0x61 && buf[261] === 0x72) sig = "tar";

  const normExt = ext === "jpeg" ? "jpg" : ext === "tif" ? "tiff" : ext === "htm" ? "html" : ext;
  const zipContainers = new Set(["docx", "xlsx", "pptx", "odt", "odp", "ods", "zip"]);
  const warnings: string[] = [];
  let mismatched = false;

  if (sig && normExt && sig !== normExt && !(sig === "zip" && zipContainers.has(normExt))) {
    mismatched = true;
    warnings.push(`Extension .${ext.toUpperCase()} does not match file signature (${sig.toUpperCase()}).`);
  }

  const detected = mismatched && sig ? sig : normExt || sig || "unknown";
  let category: LocalFormatInfo["category"] = "unknown";
  if (LOCAL_IMAGE_INPUTS.has(detected) || detected === "tiff" || detected === "avif") category = "image";
  else if (["pdf", "docx", "doc", "odt"].includes(detected)) category = "document";
  else if (["xlsx", "xls", "csv", "tsv", "ods"].includes(detected)) category = "spreadsheet";
  else if (["pptx", "ppt", "odp"].includes(detected)) category = "presentation";
  else if (["zip", "tar", "gz"].includes(detected)) category = "archive";
  else if (["mp3", "wav", "flac", "aac", "ogg", "m4a", "opus"].includes(detected)) category = "audio";
  else if (["mp4", "mov", "mkv", "webm", "avi"].includes(detected)) category = "video";
  else if (["txt", "md", "rtf", "json", "xml", "html"].includes(detected)) category = "text";

  return {
    declaredExt: ext,
    detectedFormat: detected,
    signatureFormat: sig,
    mismatchedExtension: mismatched,
    category,
    mimeType: file.type || "application/octet-stream",
    canProcessLocally: LOCAL_IMAGE_INPUTS.has(detected) || LOCAL_DATA_INPUTS.has(detected),
    warnings,
  };
}

export function canConvertImageLocally(srcFmt: string, targetFmt: string): boolean {
  const s = srcFmt.toLowerCase() === "jpeg" ? "jpg" : srcFmt.toLowerCase();
  const t = targetFmt.toLowerCase() === "jpeg" ? "jpg" : targetFmt.toLowerCase();
  return LOCAL_IMAGE_INPUTS.has(s) && LOCAL_IMAGE_OUTPUTS.has(t) && s !== t;
}

export async function convertImageLocally(
  file: File,
  options: {
    targetFormat: "png" | "jpg" | "webp";
    quality?: number;
    width?: number;
    height?: number;
    preserveAspectRatio?: boolean;
    preserveTransparency?: boolean;
    rotateAngle?: number;
    crop?: { left: number; top: number; right: number; bottom: number };
  },
): Promise<{ blob: Blob; filename: string; width: number; height: number; durationMs: number }> {
  const t0 = performance.now();
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise<HTMLImageElement>((resolve, reject) => {
      const el = new Image();
      el.onload = () => resolve(el);
      el.onerror = () => reject(new Error("Browser could not decode image."));
      el.src = url;
    });

    const sx = options.crop ? Math.max(0, options.crop.left) : 0;
    const sy = options.crop ? Math.max(0, options.crop.top) : 0;
    const sw = options.crop ? Math.max(1, Math.min(img.naturalWidth - sx, options.crop.right - sx)) : img.naturalWidth;
    const sh = options.crop ? Math.max(1, Math.min(img.naturalHeight - sy, options.crop.bottom - sy)) : img.naturalHeight;

    let targetW = options.width || sw;
    let targetH = options.height || sh;
    if (options.preserveAspectRatio !== false && (options.width || options.height)) {
      if (options.width && options.height) {
        const ratio = Math.min(options.width / sw, options.height / sh);
        targetW = Math.max(1, Math.round(sw * ratio));
        targetH = Math.max(1, Math.round(sh * ratio));
      } else if (options.width) {
        targetW = Math.max(1, options.width);
        targetH = Math.max(1, Math.round(sh * (targetW / sw)));
      } else if (options.height) {
        targetH = Math.max(1, options.height);
        targetW = Math.max(1, Math.round(sw * (targetH / sh)));
      }
    }

    const angle = ((options.rotateAngle || 0) % 360 + 360) % 360;
    const swapDims = angle === 90 || angle === 270;
    const canvas = document.createElement("canvas");
    canvas.width = swapDims ? targetH : targetW;
    canvas.height = swapDims ? targetW : targetH;

    const ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("Canvas 2D context unavailable.");

    if (options.targetFormat === "jpg" || options.preserveTransparency === false) {
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
    }

    ctx.save();
    ctx.translate(canvas.width / 2, canvas.height / 2);
    ctx.rotate((angle * Math.PI) / 180);
    ctx.drawImage(img, sx, sy, sw, sh, -targetW / 2, -targetH / 2, targetW, targetH);
    ctx.restore();

    const mime =
      options.targetFormat === "jpg"
        ? "image/jpeg"
        : options.targetFormat === "webp"
        ? "image/webp"
        : "image/png";
    const q = Math.min(1, Math.max(0.05, (options.quality ?? 88) / 100));

    const blob = await new Promise<Blob>((resolve, reject) => {
      canvas.toBlob(
        (b) => (b ? resolve(b) : reject(new Error("Canvas encoding failed."))),
        mime,
        options.targetFormat === "png" ? undefined : q,
      );
    });

    const stem = file.name.replace(/\.[^.]+$/, "") || "converted";
    return {
      blob,
      filename: `${stem}.${options.targetFormat}`,
      width: canvas.width,
      height: canvas.height,
      durationMs: Math.round(performance.now() - t0),
    };
  } finally {
    URL.revokeObjectURL(url);
  }
}

// ─── Web Worker for non-blocking Data Tools (JSON / CSV / TSV / XML) ───────

const WORKER_SCRIPT = `
self.onmessage = function(e) {
  const { id, operation, content, indent } = e.data;
  try {
    if (operation === "format_json" || operation === "validate_json") {
      const parsed = JSON.parse(content);
      const formatted = JSON.stringify(parsed, null, indent ?? 2);
      self.postMessage({ id, ok: true, valid: true, output: formatted, error: null });
      return;
    }
    if (operation === "json_to_csv" || operation === "json_to_tsv") {
      const sep = operation === "json_to_tsv" ? "\\t" : ",";
      let arr = JSON.parse(content);
      if (!Array.isArray(arr)) arr = [arr];
      if (!arr.length || typeof arr[0] !== "object") throw new Error("JSON must be an object or array of objects.");
      const headers = Array.from(new Set(arr.flatMap(r => Object.keys(r || {}))));
      const esc = (v) => {
        const s = v == null ? "" : (typeof v === "object" ? JSON.stringify(v) : String(v));
        return (s.includes(sep) || s.includes('"') || s.includes("\\n")) ? '"' + s.replace(/"/g, '""') + '"' : s;
      };
      const lines = [headers.map(esc).join(sep), ...arr.map(r => headers.map(h => esc(r[h])).join(sep))];
      self.postMessage({ id, ok: true, valid: true, output: lines.join("\\n"), error: null });
      return;
    }
    if (operation === "csv_to_json" || operation === "tsv_to_json") {
      const sep = operation === "tsv_to_json" ? "\\t" : ",";
      const lines = content.trim().split(/\\r?\\n/).filter(Boolean);
      if (lines.length < 1) throw new Error("Empty delimited input.");
      const parseLine = (ln) => {
        const out = []; let cur = ""; let q = false;
        for (let i = 0; i < ln.length; i++) {
          const ch = ln[i];
          if (ch === '"') { if (q && ln[i+1] === '"') { cur += '"'; i++; } else { q = !q; } }
          else if (ch === sep && !q) { out.push(cur); cur = ""; }
          else cur += ch;
        }
        out.push(cur);
        return out;
      };
      const headers = parseLine(lines[0]);
      const rows = lines.slice(1).map(ln => {
        const vals = parseLine(ln);
        const obj = {};
        headers.forEach((h, idx) => { obj[h] = vals[idx] ?? ""; });
        return obj;
      });
      self.postMessage({ id, ok: true, valid: true, output: JSON.stringify(rows, null, 2), error: null });
      return;
    }
    self.postMessage({ id, ok: false, valid: false, output: null, error: "Unsupported local worker operation." });
  } catch (err) {
    self.postMessage({ id, ok: true, valid: false, output: null, error: err && err.message ? err.message : String(err) });
  }
};
`;

export function runLocalDataWorker(
  operation: "format_json" | "validate_json" | "json_to_csv" | "json_to_tsv" | "csv_to_json" | "tsv_to_json",
  content: string,
  indent = 2,
): Promise<{ valid: boolean; output: string | null; error: string | null }> {
  return new Promise((resolve, reject) => {
    const blob = new Blob([WORKER_SCRIPT], { type: "application/javascript" });
    const workerUrl = URL.createObjectURL(blob);
    const worker = new Worker(workerUrl);
    const id = Math.random().toString(36).slice(2);

    worker.onmessage = (e) => {
      URL.revokeObjectURL(workerUrl);
      worker.terminate();
      resolve({ valid: e.data.valid, output: e.data.output, error: e.data.error });
    };
    worker.onerror = (err) => {
      URL.revokeObjectURL(workerUrl);
      worker.terminate();
      reject(new Error(err.message || "Worker execution failed."));
    };
    worker.postMessage({ id, operation, content, indent });
  });
}

export function triggerBlobDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
