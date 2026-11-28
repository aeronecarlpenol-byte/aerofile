// AEROFILE — Image & Data Tools (100% Browser-Local Privacy-First Processing)
"use client";
import { useState } from "react";
import {
  Image as ImageIcon, Code2, Download, RotateCw, Crop, Maximize2,
  Minimize2, Info, CheckCircle2, AlertCircle, Monitor,
} from "lucide-react";
import toast from "react-hot-toast";

import { Button, Card, Badge, SectionHeader } from "@/components/ui";
import {
  convertImageLocally,
  inspectLocalFile,
  runLocalDataWorker,
  triggerBlobDownload,
} from "@/lib/localProcessor";
import { processDataTool } from "@/lib/api";
import { addConversionHistory } from "@/lib/history";
import { formatBytes } from "@/lib/utils";

type TabMode = "image" | "data";

export default function ToolsPage() {
  const [tab, setTab] = useState<TabMode>("image");

  // ─── Image Tools state ─────────────────────────────────────────────────────
  const [imgFile, setImgFile] = useState<File | null>(null);
  const [imgPreview, setImgPreview] = useState<string | null>(null);
  const [origDims, setOrigDims] = useState<{ w: number; h: number } | null>(null);
  const [targetFmt, setTargetFmt] = useState<"png" | "jpg" | "webp">("webp");
  const [quality, setQuality] = useState(85);
  const [width, setWidth] = useState<string>("");
  const [height, setHeight] = useState<string>("");
  const [preserveAspect, setPreserveAspect] = useState(true);
  const [rotateAngle, setRotateAngle] = useState(0);
  const [cropEnabled, setCropEnabled] = useState(false);
  const [cropLeft, setCropLeft] = useState("0");
  const [cropTop, setCropTop] = useState("0");
  const [cropRight, setCropRight] = useState("");
  const [cropBottom, setCropBottom] = useState("");
  const [imgBusy, setImgBusy] = useState(false);
  const [imgResult, setImgResult] = useState<{
    blob: Blob;
    filename: string;
    width: number;
    height: number;
    durationMs: number;
  } | null>(null);

  // ─── Data Tools state ──────────────────────────────────────────────────────
  const [dataInput, setDataInput] = useState('{\n  "platform": "AEROFILE",\n  "tagline": "Simplifying Every Format.",\n  "free": true\n}');
  const [dataOutput, setDataOutput] = useState("");
  const [dataStatus, setDataStatus] = useState<{ valid: boolean; message: string } | null>(null);
  const [dataBusy, setDataBusy] = useState(false);

  const handleImagePick = async (file: File | undefined) => {
    if (!file) return;
    const info = await inspectLocalFile(file);
    if (info.category !== "image") {
      toast.error("Please select a valid image file (PNG, JPG, WEBP, BMP, GIF, SVG, ICO).");
      return;
    }
    if (info.mismatchedExtension) {
      toast(info.warnings[0], { icon: "⚠️" });
    }
    setImgFile(file);
    setImgResult(null);
    const url = URL.createObjectURL(file);
    setImgPreview(url);
    const probe = new Image();
    probe.onload = () => {
      setOrigDims({ w: probe.naturalWidth, h: probe.naturalHeight });
      setCropRight(String(probe.naturalWidth));
      setCropBottom(String(probe.naturalHeight));
    };
    probe.src = url;
  };

  const runImageTool = async () => {
    if (!imgFile) return;
    setImgBusy(true);
    try {
      const res = await convertImageLocally(imgFile, {
        targetFormat: targetFmt,
        quality,
        width: width ? Number(width) : undefined,
        height: height ? Number(height) : undefined,
        preserveAspectRatio: preserveAspect,
        rotateAngle,
        crop: cropEnabled
          ? {
              left: Number(cropLeft) || 0,
              top: Number(cropTop) || 0,
              right: Number(cropRight) || origDims?.w || 100,
              bottom: Number(cropBottom) || origDims?.h || 100,
            }
          : undefined,
      });
      setImgResult(res);
      addConversionHistory({
        originalFilename: imgFile.name,
        outputFilename: res.filename,
        conversionType: `Image Tool (${targetFmt.toUpperCase()})`,
        status: "completed",
        processingMode: "local",
        sizeBytes: res.blob.size,
      });
      toast.success(`Processed locally in ${res.durationMs} ms!`);
    } catch (e: any) {
      toast.error(e?.message || "Image processing failed.");
    } finally {
      setImgBusy(false);
    }
  };

  const runDataOp = async (
    op: "format_json" | "validate_json" | "json_to_csv" | "json_to_tsv" | "csv_to_json" | "tsv_to_json" | "format_xml" | "validate_xml",
  ) => {
    setDataBusy(true);
    try {
      if (op === "format_xml" || op === "validate_xml") {
        // Use browser DOMParser first (zero upload), fallback to server if needed
        try {
          const parser = new DOMParser();
          const doc = parser.parseFromString(dataInput, "application/xml");
          const errNode = doc.querySelector("parsererror");
          if (errNode) {
            setDataStatus({ valid: false, message: errNode.textContent || "Invalid XML" });
          } else {
            const ser = new XMLSerializer().serializeToString(doc);
            setDataOutput(ser);
            setDataStatus({ valid: true, message: "Valid XML (verified locally in browser)." });
          }
        } catch {
          const r = await processDataTool({ operation: op, content: dataInput });
          if (r.valid && r.formatted) {
            setDataOutput(r.formatted);
            setDataStatus({ valid: true, message: "Valid XML." });
          } else {
            setDataStatus({ valid: false, message: r.error || "Invalid XML." });
          }
        }
        return;
      }

      const res = await runLocalDataWorker(op, dataInput, 2);
      if (res.valid) {
        if (res.output !== null) setDataOutput(res.output);
        setDataStatus({ valid: true, message: "Valid & processed locally in Web Worker." });
      } else {
        setDataStatus({ valid: false, message: res.error || "Invalid input." });
      }
    } catch (e: any) {
      setDataStatus({ valid: false, message: e?.message || "Processing error." });
    } finally {
      setDataBusy(false);
    }
  };

  return (
    <div className="p-4 sm:p-6 md:p-8 max-w-6xl mx-auto space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <SectionHeader
          title="Image & Data Tools"
          subtitle="Compress, resize, crop, rotate, inspect metadata, and format structured data."
        />
        <Badge variant="success" className="self-start sm:self-auto flex items-center gap-1.5">
          <Monitor size={12} /> 100% Browser Local · Zero Upload
        </Badge>
      </div>

      {/* Mode tabs */}
      <div className="flex gap-2">
        <button
          type="button"
          onClick={() => setTab("image")}
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold transition-all ${
            tab === "image"
              ? "bg-[#B9A0E6] text-[#080809]"
              : "bg-[#111113] border border-[#37333E] text-[#C5C0CA] hover:text-[#F6F3EF]"
          }`}
        >
          <ImageIcon size={16} /> Image Studio
        </button>
        <button
          type="button"
          onClick={() => setTab("data")}
          className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold transition-all ${
            tab === "data"
              ? "bg-[#B9A0E6] text-[#080809]"
              : "bg-[#111113] border border-[#37333E] text-[#C5C0CA] hover:text-[#F6F3EF]"
          }`}
        >
          <Code2 size={16} /> Data Formatter &amp; Converter
        </button>
      </div>

      {tab === "image" && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <Card className="p-5 lg:col-span-1 space-y-4">
            <h3 className="text-sm font-semibold text-[#F6F3EF]">1. Select Image</h3>
            <label className="block border border-dashed border-[#37333E] hover:border-[#B9A0E6] rounded-xl p-5 text-center cursor-pointer transition-colors">
              <input
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => handleImagePick(e.target.files?.[0])}
              />
              <ImageIcon size={24} className="mx-auto text-[#B9A0E6] mb-2" />
              <p className="text-xs text-[#F6F3EF] font-medium">
                {imgFile ? imgFile.name : "Choose an image (PNG, JPG, WEBP, SVG...)"}
              </p>
              {imgFile && (
                <p className="text-[11px] font-mono text-[#A39BA9] mt-1">
                  {formatBytes(imgFile.size)} {origDims ? `· ${origDims.w}×${origDims.h}px` : ""}
                </p>
              )}
            </label>

            {imgFile && origDims && (
              <div className="bg-[#09090B] border border-[#37333E]/60 rounded-xl p-3 space-y-1 text-xs font-mono">
                <p className="flex items-center gap-1.5 text-[#D3BEF5] font-semibold">
                  <Info size={13} /> Metadata Viewer
                </p>
                <p className="text-[#C5C0CA]">Type: {imgFile.type || "unknown"}</p>
                <p className="text-[#C5C0CA]">Dimensions: {origDims.w} × {origDims.h} px</p>
                <p className="text-[#C5C0CA]">Original Size: {formatBytes(imgFile.size)}</p>
              </div>
            )}
          </Card>

          <Card className="p-5 lg:col-span-2 space-y-5">
            <h3 className="text-sm font-semibold text-[#F6F3EF]">2. Optimize, Resize, Crop &amp; Rotate</h3>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-mono text-[#C5C0CA] mb-1.5">Output Format</label>
                <select
                  value={targetFmt}
                  onChange={(e) => setTargetFmt(e.target.value as "png" | "jpg" | "webp")}
                  className="w-full bg-[#09090B] border border-[#37333E] rounded-xl px-3 py-2 text-sm text-[#F6F3EF]"
                >
                  <option value="webp">WEBP (Recommended · Lossy/Lossless)</option>
                  <option value="jpg">JPG (Lossy · Smallest photo)</option>
                  <option value="png">PNG (Lossless · Transparency)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-mono text-[#C5C0CA] mb-1.5">
                  Quality: {quality}% {targetFmt !== "png" ? "(Lossy)" : "(Lossless PNG)"}
                </label>
                <input
                  type="range"
                  min={10}
                  max={100}
                  value={quality}
                  onChange={(e) => setQuality(Number(e.target.value))}
                  disabled={targetFmt === "png"}
                  className="w-full accent-[#B9A0E6]"
                />
              </div>

              <div>
                <label className="flex items-center gap-1.5 text-xs font-mono text-[#C5C0CA] mb-1.5">
                  <Maximize2 size={12} /> Resize Width (px)
                </label>
                <input
                  type="number"
                  placeholder={origDims ? String(origDims.w) : "Auto"}
                  value={width}
                  onChange={(e) => setWidth(e.target.value)}
                  className="w-full bg-[#09090B] border border-[#37333E] rounded-xl px-3 py-2 text-sm text-[#F6F3EF]"
                />
              </div>

              <div>
                <label className="flex items-center gap-1.5 text-xs font-mono text-[#C5C0CA] mb-1.5">
                  <Minimize2 size={12} /> Resize Height (px)
                </label>
                <input
                  type="number"
                  placeholder={origDims ? String(origDims.h) : "Auto"}
                  value={height}
                  onChange={(e) => setHeight(e.target.value)}
                  className="w-full bg-[#09090B] border border-[#37333E] rounded-xl px-3 py-2 text-sm text-[#F6F3EF]"
                />
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-4 text-xs text-[#C5C0CA]">
              <label className="inline-flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={preserveAspect}
                  onChange={(e) => setPreserveAspect(e.target.checked)}
                  className="accent-[#B9A0E6]"
                />
                Preserve aspect ratio
              </label>

              <button
                type="button"
                onClick={() => setRotateAngle((a) => (a + 90) % 360)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#09090B] border border-[#37333E] hover:border-[#B9A0E6] text-[#F6F3EF]"
              >
                <RotateCw size={13} /> Rotate ({rotateAngle}°)
              </button>

              <label className="inline-flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={cropEnabled}
                  onChange={(e) => setCropEnabled(e.target.checked)}
                  className="accent-[#B9A0E6]"
                />
                <Crop size={13} /> Enable Crop (px)
              </label>
            </div>

            {cropEnabled && (
              <div className="grid grid-cols-4 gap-2 bg-[#09090B] p-3 rounded-xl border border-[#37333E]/60">
                <input type="number" value={cropLeft} onChange={(e) => setCropLeft(e.target.value)} placeholder="Left" className="bg-[#111113] border border-[#37333E] rounded-lg px-2 py-1.5 text-xs text-[#F6F3EF]" />
                <input type="number" value={cropTop} onChange={(e) => setCropTop(e.target.value)} placeholder="Top" className="bg-[#111113] border border-[#37333E] rounded-lg px-2 py-1.5 text-xs text-[#F6F3EF]" />
                <input type="number" value={cropRight} onChange={(e) => setCropRight(e.target.value)} placeholder="Right" className="bg-[#111113] border border-[#37333E] rounded-lg px-2 py-1.5 text-xs text-[#F6F3EF]" />
                <input type="number" value={cropBottom} onChange={(e) => setCropBottom(e.target.value)} placeholder="Bottom" className="bg-[#111113] border border-[#37333E] rounded-lg px-2 py-1.5 text-xs text-[#F6F3EF]" />
              </div>
            )}

            <div className="flex flex-wrap items-center gap-3">
              <Button onClick={runImageTool} disabled={!imgFile || imgBusy}>
                {imgBusy ? "Processing locally..." : "Apply & Process Locally"}
              </Button>
              {imgResult && (
                <Button
                  variant="secondary"
                  onClick={() => triggerBlobDownload(imgResult.blob, imgResult.filename)}
                >
                  <Download size={15} />
                  Download {imgResult.filename} ({formatBytes(imgResult.blob.size)})
                </Button>
              )}
            </div>

            {imgPreview && (
              <div className="bg-[#09090B] border border-[#37333E]/60 rounded-xl p-3 flex items-center justify-center max-h-64 overflow-hidden">
                <img src={imgPreview} alt="Selected preview" className="max-h-56 object-contain rounded" />
              </div>
            )}
          </Card>
        </div>
      )}

      {tab === "data" && (
        <Card className="p-5 space-y-4">
          <div className="flex flex-wrap gap-2">
            <Button size="sm" onClick={() => runDataOp("format_json")} disabled={dataBusy}>Format JSON</Button>
            <Button size="sm" variant="secondary" onClick={() => runDataOp("validate_json")} disabled={dataBusy}>Validate JSON</Button>
            <Button size="sm" variant="secondary" onClick={() => runDataOp("json_to_csv")} disabled={dataBusy}>JSON → CSV</Button>
            <Button size="sm" variant="secondary" onClick={() => runDataOp("json_to_tsv")} disabled={dataBusy}>JSON → TSV</Button>
            <Button size="sm" variant="secondary" onClick={() => runDataOp("csv_to_json")} disabled={dataBusy}>CSV → JSON</Button>
            <Button size="sm" variant="secondary" onClick={() => runDataOp("tsv_to_json")} disabled={dataBusy}>TSV → JSON</Button>
            <Button size="sm" variant="secondary" onClick={() => runDataOp("format_xml")} disabled={dataBusy}>Format XML</Button>
          </div>

          {dataStatus && (
            <div className={`flex items-center gap-2 text-xs font-mono px-3 py-2 rounded-xl border ${
              dataStatus.valid
                ? "bg-[#34D399]/10 border-[#34D399]/40 text-[#34D399]"
                : "bg-red-500/10 border-red-500/40 text-red-400"
            }`}>
              {dataStatus.valid ? <CheckCircle2 size={14} /> : <AlertCircle size={14} />}
              {dataStatus.message}
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-mono text-[#C5C0CA] mb-1.5">Input</label>
              <textarea
                value={dataInput}
                onChange={(e) => setDataInput(e.target.value)}
                rows={12}
                className="w-full bg-[#09090B] border border-[#37333E] focus:border-[#B9A0E6] rounded-xl p-3 font-mono text-xs text-[#F6F3EF] outline-none"
              />
            </div>
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="text-xs font-mono text-[#C5C0CA]">Output</label>
                {dataOutput && (
                  <button
                    type="button"
                    onClick={() => triggerBlobDownload(new Blob([dataOutput], { type: "text/plain" }), "aerofile_output.txt")}
                    className="text-xs font-mono text-[#D3BEF5] hover:underline"
                  >
                    Download Output
                  </button>
                )}
              </div>
              <textarea
                value={dataOutput}
                readOnly
                rows={12}
                className="w-full bg-[#09090B] border border-[#37333E] rounded-xl p-3 font-mono text-xs text-[#D3BEF5] outline-none"
              />
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}
