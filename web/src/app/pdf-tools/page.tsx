// AEROFILE — Advanced PDF Toolkit
"use client";
import { useState } from "react";
import {
  FileText, RotateCw, Trash2, Scissors, Minimize2, Download,
  Copy, ArrowUpDown, Hash, Stamp, FilePlus2, Lock, Unlock, Info, CheckCircle2,
} from "lucide-react";
import toast from "react-hot-toast";

import { DropZone } from "@/components/upload/DropZone";
import { Button, Card, Badge, SectionHeader, EmptyState } from "@/components/ui";
import {
  uploadFiles, rotatePDF, deletePDFPages, extractPDFPages,
  reorderPDFPages, duplicatePDFPages, splitPDF, compressPDF,
  addPDFPageNumbers, addPDFWatermark, addPDFBlankPages,
  protectPDF, unlockPDF, getPDFMetadata, updatePDFMetadata,
  triggerDownload,
} from "@/lib/api";
import { formatBytes, cn } from "@/lib/utils";
import type { UploadedFile } from "@/types";

type Category = "organize" | "optimize" | "edit" | "security";
type Tool =
  | "rotate" | "delete" | "extract" | "reorder" | "duplicate" | "split"
  | "compress"
  | "page_numbers" | "watermark" | "blank_pages"
  | "protect" | "unlock" | "metadata";

const CATEGORIES: { id: Category; label: string }[] = [
  { id: "organize", label: "Organize" },
  { id: "optimize", label: "Optimize" },
  { id: "edit",     label: "Edit" },
  { id: "security", label: "Security & Metadata" },
];

const TOOLS: { id: Tool; cat: Category; icon: any; label: string; desc: string }[] = [
  { id: "rotate",       cat: "organize", icon: RotateCw,    label: "Rotate Pages",    desc: "Rotate all or selected pages" },
  { id: "delete",       cat: "organize", icon: Trash2,      label: "Delete Pages",    desc: "Remove unwanted pages" },
  { id: "extract",      cat: "organize", icon: FileText,    label: "Extract Pages",   desc: "Save selected pages as new PDF" },
  { id: "reorder",      cat: "organize", icon: ArrowUpDown, label: "Reorder Pages",   desc: "Custom 1-based page sequence" },
  { id: "duplicate",    cat: "organize", icon: Copy,        label: "Duplicate Pages", desc: "Clone specific pages" },
  { id: "split",        cat: "organize", icon: Scissors,    label: "Split PDF",       desc: "Split into parts + ZIP" },
  { id: "compress",     cat: "optimize", icon: Minimize2,   label: "Compress PDF",    desc: "Optimize with quality presets" },
  { id: "page_numbers", cat: "edit",     icon: Hash,        label: "Page Numbers",    desc: "Stamp page numbers" },
  { id: "watermark",    cat: "edit",     icon: Stamp,       label: "Watermark",       desc: "Diagonal text watermark" },
  { id: "blank_pages",  cat: "edit",     icon: FilePlus2,   label: "Blank Pages",     desc: "Insert blank pages" },
  { id: "protect",      cat: "security", icon: Lock,        label: "Protect PDF",     desc: "Password & permission locks" },
  { id: "unlock",       cat: "security", icon: Unlock,      label: "Unlock PDF",      desc: "Remove password (authorized)" },
  { id: "metadata",     cat: "security", icon: Info,        label: "Metadata",        desc: "View & edit title/author" },
];

export default function PdfToolsPage() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [uploadedFile, setUploadedFile] = useState<UploadedFile | null>(null);
  const [category, setCategory] = useState<Category>("organize");
  const [activeTool, setActiveTool] = useState<Tool>("rotate");
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState<any>(null);

  // Tool states
  const [rotateAngle, setRotateAngle] = useState<90 | 180 | 270>(90);
  const [pageInput, setPageInput] = useState("");
  const [compressPreset, setCompressPreset] = useState<"max_quality" | "balanced" | "smallest">("balanced");
  const [numberPos, setNumberPos] = useState("bottom_center");
  const [startNum, setStartNum] = useState(1);
  const [watermarkText, setWatermarkText] = useState("AEROFILE");
  const [watermarkOpacity, setWatermarkOpacity] = useState(0.25);
  const [blankCount, setBlankCount] = useState(1);
  const [pdfPassword, setPdfPassword] = useState("");
  const [allowPrint, setAllowPrint] = useState(true);
  const [allowCopy, setAllowCopy] = useState(true);
  const [metaTitle, setMetaTitle] = useState("");
  const [metaAuthor, setMetaAuthor] = useState("");
  const [loadedMeta, setLoadedMeta] = useState<Record<string, string> | null>(null);

  const parsePages = (s: string): number[] =>
    s.split(",").map((x) => parseInt(x.trim(), 10)).filter((n) => !isNaN(n) && n > 0);

  const handleFiles = async (files: File[]) => {
    if (!files.length) return;
    try {
      const res = await uploadFiles([files[0]], sessionId ?? undefined);
      const file = res.files[0];
      setSessionId(res.session_id);
      setUploadedFile(file);
      setResult(null);
      setLoadedMeta(null);
      toast.success("PDF uploaded.");
      getPDFMetadata(res.session_id, file.file_id)
        .then((m) => {
          setLoadedMeta(m.metadata);
          setMetaTitle(m.metadata.Title ?? "");
          setMetaAuthor(m.metadata.Author ?? "");
        })
        .catch(() => {});
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Upload failed.");
    }
  };

  const runTool = async () => {
    if (!sessionId || !uploadedFile) return;
    setProcessing(true);
    setResult(null);
    const sid = sessionId;
    const fid = uploadedFile.file_id;
    const pages = parsePages(pageInput);

    try {
      let res: any;
      switch (activeTool) {
        case "rotate":
          res = await rotatePDF({ session_id: sid, file_id: fid, pages, angle: rotateAngle });
          break;
        case "delete":
          res = await deletePDFPages({ session_id: sid, file_id: fid, pages });
          break;
        case "extract":
          res = await extractPDFPages({ session_id: sid, file_id: fid, pages });
          break;
        case "reorder":
          res = await reorderPDFPages({ session_id: sid, file_id: fid, page_order: pages });
          break;
        case "duplicate":
          res = await duplicatePDFPages({ session_id: sid, file_id: fid, pages });
          break;
        case "split":
          res = await splitPDF({ session_id: sid, file_id: fid, split_at_pages: pages });
          break;
        case "compress":
          res = await compressPDF({ session_id: sid, file_id: fid, quality: 75, preset: compressPreset });
          break;
        case "page_numbers":
          res = await addPDFPageNumbers({ session_id: sid, file_id: fid, position: numberPos, start_number: startNum });
          break;
        case "watermark":
          res = await addPDFWatermark({ session_id: sid, file_id: fid, text: watermarkText, opacity: watermarkOpacity });
          break;
        case "blank_pages":
          res = await addPDFBlankPages({ session_id: sid, file_id: fid, insert_at: pages, count: blankCount });
          break;
        case "protect":
          res = await protectPDF({ session_id: sid, file_id: fid, password: pdfPassword, allow_printing: allowPrint, allow_copying: allowCopy });
          break;
        case "unlock":
          res = await unlockPDF({ session_id: sid, file_id: fid, password: pdfPassword });
          break;
        case "metadata":
          res = await updatePDFMetadata({ session_id: sid, file_id: fid, title: metaTitle, author: metaAuthor });
          break;
      }
      setResult(res);
      toast.success("PDF operation complete!");
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Operation failed.");
    } finally {
      setProcessing(false);
    }
  };

  const visibleTools = TOOLS.filter((t) => t.cat === category);

  return (
    <div className="p-4 sm:p-6 md:p-8 max-w-4xl mx-auto space-y-6 sm:space-y-8 animate-fade-in">
      <SectionHeader
        title="Advanced PDF Toolkit"
        subtitle="Organize, optimize, stamp, and secure PDF documents with verified output."
        action={
          <Badge color="blue">
            <FileText size={12} /> 13 PDF Tools
          </Badge>
        }
      />

      <DropZone onFiles={handleFiles} compact />

      {uploadedFile ? (
        <div className="space-y-5">
          <Card className="p-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-sm font-semibold text-[#F6F3EF]">{uploadedFile.original_name}</p>
              <p className="text-xs font-mono text-[#C5C0CA]">
                {formatBytes(uploadedFile.size_bytes)}
                {uploadedFile.page_count ? ` · ${uploadedFile.page_count} page(s)` : ""}
              </p>
            </div>
            <Badge color="blue">ACTIVE PDF</Badge>
          </Card>

          {/* Category Tabs */}
          <div className="flex flex-wrap gap-2">
            {CATEGORIES.map((c) => (
              <button
                key={c.id}
                onClick={() => {
                  setCategory(c.id);
                  const first = TOOLS.find((t) => t.cat === c.id);
                  if (first) setActiveTool(first.id);
                  setResult(null);
                }}
                className={cn(
                  "px-3.5 py-1.5 rounded-lg text-xs font-mono uppercase border transition-colors",
                  category === c.id
                    ? "bg-[#B9A0E6] border-[#D3BEF5] text-white"
                    : "bg-[#111113] border-[#37333E] text-[#C5C0CA] hover:text-[#F6F3EF]"
                )}
              >
                {c.label}
              </button>
            ))}
          </div>

          {/* Tool Selector Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            {visibleTools.map(({ id, icon: Icon, label, desc }) => (
              <button
                key={id}
                onClick={() => { setActiveTool(id); setResult(null); }}
                className={cn(
                  "text-left p-3.5 rounded-xl border transition-all",
                  activeTool === id
                    ? "bg-[#1B191F] border-[#D3BEF5]/70 shadow-glow"
                    : "bg-[#111113] border-[#37333E]/60 hover:border-[#B9A0E6]"
                )}
              >
                <div className="flex items-center gap-2 text-[#D3BEF5] mb-1">
                  <Icon size={15} />
                  <span className="text-sm font-semibold text-[#F6F3EF]">{label}</span>
                </div>
                <p className="text-xs text-[#C5C0CA]">{desc}</p>
              </button>
            ))}
          </div>

          {/* Contextual Tool Settings */}
          <Card className="p-5 space-y-4">
            {(activeTool === "rotate" || activeTool === "delete" || activeTool === "extract" || activeTool === "reorder" || activeTool === "duplicate" || activeTool === "split" || activeTool === "blank_pages") && (
              <div className="space-y-1.5">
                <label className="text-xs font-mono text-[#C5C0CA] block">
                  {activeTool === "rotate" ? "Pages (comma-separated, blank = all)"
                   : activeTool === "split" ? "Split before pages (e.g. 3, 6)"
                   : activeTool === "reorder" ? "New page order (e.g. 3, 1, 2)"
                   : activeTool === "blank_pages" ? "Insert before pages (blank = append at end)"
                   : "Target pages (e.g. 1, 3, 5)"}
                </label>
                <input
                  type="text"
                  value={pageInput}
                  onChange={(e) => setPageInput(e.target.value)}
                  placeholder="e.g. 1, 2, 3"
                  className="w-full bg-[#080809] border border-[#37333E] rounded-lg px-3 py-2 text-sm text-[#F6F3EF] font-mono"
                />
              </div>
            )}

            {activeTool === "rotate" && (
              <div className="flex gap-2">
                {([90, 180, 270] as const).map((ang) => (
                  <button
                    key={ang}
                    onClick={() => setRotateAngle(ang)}
                    className={cn(
                      "px-3 py-1.5 rounded-lg text-xs font-mono border",
                      rotateAngle === ang ? "bg-[#B9A0E6] border-[#D3BEF5] text-white" : "bg-[#080809] border-[#37333E] text-[#C5C0CA]"
                    )}
                  >
                    {ang}°
                  </button>
                ))}
              </div>
            )}

            {activeTool === "compress" && (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                {[
                  { id: "max_quality", label: "Maximum Quality" },
                  { id: "balanced",    label: "Balanced" },
                  { id: "smallest",    label: "Smallest File" },
                ].map((p) => (
                  <button
                    key={p.id}
                    onClick={() => setCompressPreset(p.id as any)}
                    className={cn(
                      "p-2.5 rounded-lg text-xs font-mono border",
                      compressPreset === p.id ? "bg-[#B9A0E6] border-[#D3BEF5] text-white" : "bg-[#080809] border-[#37333E] text-[#C5C0CA]"
                    )}
                  >
                    {p.label}
                  </button>
                ))}
              </div>
            )}

            {activeTool === "page_numbers" && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                <div>
                  <label className="font-mono text-[#C5C0CA] block mb-1">Position</label>
                  <select value={numberPos} onChange={(e) => setNumberPos(e.target.value)} className="w-full bg-[#080809] border border-[#37333E] rounded-lg px-3 py-2 text-[#F6F3EF]">
                    <option value="bottom_center">Bottom Center</option>
                    <option value="bottom_right">Bottom Right</option>
                    <option value="top_right">Top Right</option>
                  </select>
                </div>
                <div>
                  <label className="font-mono text-[#C5C0CA] block mb-1">Start Number</label>
                  <input type="number" min={1} value={startNum} onChange={(e) => setStartNum(Number(e.target.value))} className="w-full bg-[#080809] border border-[#37333E] rounded-lg px-3 py-2 text-[#F6F3EF]" />
                </div>
              </div>
            )}

            {activeTool === "watermark" && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                <div>
                  <label className="font-mono text-[#C5C0CA] block mb-1">Watermark Text</label>
                  <input type="text" value={watermarkText} onChange={(e) => setWatermarkText(e.target.value)} className="w-full bg-[#080809] border border-[#37333E] rounded-lg px-3 py-2 text-[#F6F3EF]" />
                </div>
                <div>
                  <label className="font-mono text-[#C5C0CA] block mb-1">Opacity ({Math.round(watermarkOpacity * 100)}%)</label>
                  <input type="range" min={0.1} max={0.8} step={0.05} value={watermarkOpacity} onChange={(e) => setWatermarkOpacity(Number(e.target.value))} className="w-full accent-[#B9A0E6] mt-2" />
                </div>
              </div>
            )}

            {activeTool === "blank_pages" && (
              <div>
                <label className="font-mono text-xs text-[#C5C0CA] block mb-1">Blank Pages to Insert</label>
                <input type="number" min={1} max={20} value={blankCount} onChange={(e) => setBlankCount(Number(e.target.value))} className="w-32 bg-[#080809] border border-[#37333E] rounded-lg px-3 py-2 text-sm text-[#F6F3EF]" />
              </div>
            )}

            {(activeTool === "protect" || activeTool === "unlock") && (
              <div className="space-y-3 text-xs">
                <div>
                  <label className="font-mono text-[#C5C0CA] block mb-1">
                    {activeTool === "protect" ? "Set Password" : "Current Authorized Password"}
                  </label>
                  <input type="password" value={pdfPassword} onChange={(e) => setPdfPassword(e.target.value)} className="w-full bg-[#080809] border border-[#37333E] rounded-lg px-3 py-2 text-sm text-[#F6F3EF]" />
                </div>
                {activeTool === "protect" && (
                  <div className="flex flex-wrap gap-4">
                    <label className="flex items-center gap-2 text-[#F6F3EF]">
                      <input type="checkbox" checked={allowPrint} onChange={(e) => setAllowPrint(e.target.checked)} className="accent-[#B9A0E6]" />
                      Allow Printing
                    </label>
                    <label className="flex items-center gap-2 text-[#F6F3EF]">
                      <input type="checkbox" checked={allowCopy} onChange={(e) => setAllowCopy(e.target.checked)} className="accent-[#B9A0E6]" />
                      Allow Copying
                    </label>
                  </div>
                )}
              </div>
            )}

            {activeTool === "metadata" && (
              <div className="space-y-3 text-xs">
                {loadedMeta && (
                  <p className="font-mono text-[#D3BEF5]">Current keys: {Object.keys(loadedMeta).join(", ") || "None"}</p>
                )}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <input type="text" placeholder="Title" value={metaTitle} onChange={(e) => setMetaTitle(e.target.value)} className="bg-[#080809] border border-[#37333E] rounded-lg px-3 py-2 text-[#F6F3EF]" />
                  <input type="text" placeholder="Author" value={metaAuthor} onChange={(e) => setMetaAuthor(e.target.value)} className="bg-[#080809] border border-[#37333E] rounded-lg px-3 py-2 text-[#F6F3EF]" />
                </div>
              </div>
            )}

            <div className="flex justify-end pt-1">
              <Button className="w-full sm:w-auto" loading={processing} onClick={runTool}>
                Apply {TOOLS.find((t) => t.id === activeTool)?.label}
              </Button>
            </div>
          </Card>

          {result && (
            <Card className="p-5 border-[#D3BEF5]/40 space-y-3">
              {result.parts ? (
                <div className="space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="text-sm font-semibold text-[#F6F3EF]">Split into {result.parts.length} parts</p>
                    {result.zip_download_url && (
                      <Button size="sm" onClick={() => triggerDownload(result.job_id, "split_parts.zip")} icon={<Download size={14} />}>
                        Download All (ZIP)
                      </Button>
                    )}
                  </div>
                  <div className="space-y-1.5">
                    {result.parts.map((p: any) => (
                      <div key={p.filename} className="flex items-center justify-between text-xs bg-[#080809]/60 border border-[#37333E]/50 rounded-lg px-3 py-2">
                        <span className="font-mono text-[#F6F3EF]">{p.filename} ({p.page_count}p · {formatBytes(p.size_bytes)})</span>
                        <Button size="sm" variant="ghost" onClick={() => triggerDownload(result.job_id, p.filename)}>Download</Button>
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <CheckCircle2 size={20} className="text-[#34D399]" />
                    <div>
                      <p className="text-sm font-semibold text-[#F6F3EF]">{result.output_filename}</p>
                      <p className="text-xs font-mono text-[#C5C0CA]">
                        {formatBytes(result.size_bytes)}{result.page_count ? ` · ${result.page_count} page(s)` : ""}
                      </p>
                    </div>
                  </div>
                  <Button className="w-full sm:w-auto" onClick={() => triggerDownload(result.job_id, result.output_filename)} icon={<Download size={15} />}>
                    Download PDF
                  </Button>
                </div>
              )}
            </Card>
          )}
        </div>
      ) : (
        <EmptyState
          icon={<FileText size={24} />}
          title="Upload a PDF to get started"
          description="Use Organize, Optimize, Edit, or Security tools on any PDF."
        />
      )}
    </div>
  );
}
