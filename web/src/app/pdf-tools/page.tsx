// UNIFILE — PDF Tools Page
"use client";
import { useState } from "react";
import {
  FileText, RotateCw, Trash2, Scissors, Minimize2,
  Download, ChevronDown, ChevronUp, AlertCircle,
} from "lucide-react";
import toast from "react-hot-toast";

import { DropZone } from "@/components/upload/DropZone";
import { Button, Card, Badge, SectionHeader, EmptyState } from "@/components/ui";
import {
  uploadFiles, rotatePDF, deletePDFPages,
  splitPDF, compressPDF, triggerDownload,
} from "@/lib/api";
import { formatBytes, getFileTypeColor } from "@/lib/utils";
import type { UploadedFile, JobResult } from "@/types";

type Tool = "rotate" | "delete" | "split" | "compress";

const TOOLS: { id: Tool; icon: any; label: string; desc: string }[] = [
  { id: "rotate",   icon: RotateCw,   label: "Rotate Pages",  desc: "Rotate all or specific pages" },
  { id: "delete",   icon: Trash2,     label: "Delete Pages",  desc: "Remove pages from a PDF" },
  { id: "split",    icon: Scissors,   label: "Split PDF",     desc: "Split into multiple PDFs" },
  { id: "compress", icon: Minimize2,  label: "Compress PDF",  desc: "Reduce file size" },
];

export default function PdfToolsPage() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [uploadedFile, setUploadedFile] = useState<UploadedFile | null>(null);
  const [activeTool, setActiveTool] = useState<Tool | null>(null);
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState<any>(null);

  // Tool params
  const [rotateAngle, setRotateAngle] = useState<90 | 180 | 270>(90);
  const [rotateAllPages, setRotateAllPages] = useState(true);
  const [rotatePageList, setRotatePageList] = useState("");

  const [deletePageList, setDeletePageList] = useState("");
  const [splitPageList, setSplitPageList] = useState("");
  const [compressQuality, setCompressQuality] = useState(75);

  const handleFiles = async (files: File[]) => {
    if (!files.length) return;
    try {
      const res = await uploadFiles([files[0]], sessionId ?? undefined);
      setSessionId(res.session_id);
      setUploadedFile(res.files[0]);
      setResult(null);
      toast.success("PDF uploaded.");
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Upload failed.");
    }
  };

  const parsePageList = (s: string): number[] =>
    s.split(",").map((x) => parseInt(x.trim())).filter((n) => !isNaN(n) && n > 0);

  const handleProcess = async () => {
    if (!sessionId || !uploadedFile || !activeTool) return;
    setProcessing(true);
    setResult(null);
    try {
      let res: any;
      switch (activeTool) {
        case "rotate": {
          const pages = rotateAllPages ? [] : parsePageList(rotatePageList);
          res = await rotatePDF({ session_id: sessionId, file_id: uploadedFile.file_id, pages, angle: rotateAngle });
          break;
        }
        case "delete": {
          const pages = parsePageList(deletePageList);
          if (!pages.length) { toast.error("Enter page numbers to delete."); setProcessing(false); return; }
          res = await deletePDFPages({ session_id: sessionId, file_id: uploadedFile.file_id, pages });
          break;
        }
        case "split": {
          const pages = parsePageList(splitPageList);
          if (!pages.length) { toast.error("Enter split points."); setProcessing(false); return; }
          res = await splitPDF({ session_id: sessionId, file_id: uploadedFile.file_id, split_at_pages: pages });
          break;
        }
        case "compress": {
          res = await compressPDF({ session_id: sessionId, file_id: uploadedFile.file_id, quality: compressQuality });
          break;
        }
      }
      setResult({ tool: activeTool, ...res });
      toast.success("Done!");
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Operation failed.");
    } finally {
      setProcessing(false);
    }
  };

  return (
    <div className="p-8 max-w-3xl mx-auto space-y-8 animate-fade-in">
      <SectionHeader
        title="PDF Tools"
        subtitle="Rotate, delete pages, split, and compress PDF files."
        action={<Badge color="orange"><FileText size={12} /> PDF</Badge>}
      />

      {/* Upload */}
      <Card className="p-6">
        <h3 className="font-semibold text-slate-200 mb-4">1. Upload PDF</h3>
        <DropZone onFiles={handleFiles} compact />
        {uploadedFile && (
          <div className="mt-4 flex items-center gap-3 bg-surface border border-surface-border rounded-xl px-4 py-3">
            <FileText size={20} className="text-red-400" />
            <div>
              <p className="text-sm font-medium text-slate-200">{uploadedFile.original_name}</p>
              <p className="text-xs text-slate-500">
                {formatBytes(uploadedFile.size_bytes)}
                {uploadedFile.page_count ? ` · ${uploadedFile.page_count} pages` : ""}
              </p>
            </div>
          </div>
        )}
      </Card>

      {/* Tools */}
      {uploadedFile && (
        <Card className="p-6 animate-slide-up">
          <h3 className="font-semibold text-slate-200 mb-4">2. Choose Tool</h3>
          <div className="grid grid-cols-2 gap-3">
            {TOOLS.map(({ id, icon: Icon, label, desc }) => (
              <button
                key={id}
                onClick={() => { setActiveTool(id); setResult(null); }}
                className={`p-4 rounded-xl border text-left transition-all flex items-start gap-3 ${
                  activeTool === id
                    ? "border-violet-500 bg-violet-500/10"
                    : "border-surface-border bg-surface hover:border-violet-500/40"
                }`}
              >
                <Icon size={18} className={activeTool === id ? "text-violet-400" : "text-slate-500"} />
                <div>
                  <p className="font-semibold text-sm text-slate-200">{label}</p>
                  <p className="text-xs text-slate-500 mt-0.5">{desc}</p>
                </div>
              </button>
            ))}
          </div>
        </Card>
      )}

      {/* Tool Options */}
      {activeTool && uploadedFile && (
        <Card className="p-6 animate-slide-up">
          <h3 className="font-semibold text-slate-200 mb-4">3. Options</h3>

          {activeTool === "rotate" && (
            <div className="space-y-4">
              <div>
                <label className="text-sm text-slate-400 font-medium">Rotation Angle</label>
                <div className="flex gap-2 mt-2">
                  {([90, 180, 270] as const).map((a) => (
                    <button key={a} onClick={() => setRotateAngle(a)}
                      className={`px-4 py-2 rounded-lg border text-sm font-medium transition-all ${
                        rotateAngle === a ? "border-violet-500 bg-violet-500/10 text-violet-300" : "border-surface-border text-slate-400"
                      }`}>{a}°</button>
                  ))}
                </div>
              </div>
              <div className="flex items-center gap-3">
                <input type="checkbox" id="allPages" checked={rotateAllPages}
                  onChange={(e) => setRotateAllPages(e.target.checked)} className="accent-violet-500" />
                <label htmlFor="allPages" className="text-sm text-slate-300">Rotate all pages</label>
              </div>
              {!rotateAllPages && (
                <div>
                  <label className="text-sm text-slate-400">Page numbers (comma-separated, 1-based)</label>
                  <input className="input-field w-full mt-1" placeholder="e.g. 1, 3, 5"
                    value={rotatePageList} onChange={(e) => setRotatePageList(e.target.value)} />
                </div>
              )}
            </div>
          )}

          {activeTool === "delete" && (
            <div>
              <label className="text-sm text-slate-400">Pages to delete (comma-separated, 1-based)</label>
              <input className="input-field w-full mt-2" placeholder="e.g. 2, 4, 7"
                value={deletePageList} onChange={(e) => setDeletePageList(e.target.value)} />
              <p className="text-xs text-slate-500 mt-2">
                PDF has {uploadedFile.page_count ?? "?"} page(s). Cannot delete all pages.
              </p>
            </div>
          )}

          {activeTool === "split" && (
            <div>
              <label className="text-sm text-slate-400">Split before these pages (comma-separated, 1-based)</label>
              <input className="input-field w-full mt-2" placeholder="e.g. 3, 6"
                value={splitPageList} onChange={(e) => setSplitPageList(e.target.value)} />
              <p className="text-xs text-slate-500 mt-2">
                E.g. entering "3" on a 5-page PDF → Part 1: pages 1-2, Part 2: pages 3-5
              </p>
            </div>
          )}

          {activeTool === "compress" && (
            <div>
              <label className="text-sm text-slate-400 font-medium">
                Image quality: <span className="text-violet-400">{compressQuality}%</span>
              </label>
              <input type="range" min={10} max={100} value={compressQuality}
                onChange={(e) => setCompressQuality(Number(e.target.value))}
                className="w-full mt-2 accent-violet-500" />
              <p className="text-xs text-slate-500 mt-1">Lower = smaller file, more compression artifacts</p>
            </div>
          )}

          <div className="flex justify-end mt-6">
            <Button onClick={handleProcess} loading={processing} size="lg">
              {processing ? "Processing…" : "Apply"}
            </Button>
          </div>
        </Card>
      )}

      {/* Result */}
      {result && (
        <Card className="p-6 border-emerald-500/25 bg-emerald-500/5 animate-slide-up">
          {result.tool === "split" ? (
            <div>
              <p className="font-semibold text-slate-100 mb-3">Split Complete — {result.parts.length} parts</p>
              <div className="space-y-2">
                {result.parts.map((part: any) => (
                  <div key={part.part} className="flex items-center justify-between bg-surface border border-surface-border rounded-xl px-4 py-3">
                    <div>
                      <p className="text-sm text-slate-200 font-medium">Part {part.part}</p>
                      <p className="text-xs text-slate-500">{part.page_count} page(s) · {formatBytes(part.size_bytes)}</p>
                    </div>
                    <Button
                      size="sm" icon={<Download size={14} />}
                      onClick={() => triggerDownload(result.job_id, part.filename)}
                    >
                      Download
                    </Button>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="flex items-center justify-between">
              <div>
                <p className="font-semibold text-slate-100">Complete</p>
                <p className="text-sm text-slate-400 mt-0.5">
                  {formatBytes(result.size_bytes)}
                  {result.page_count ? ` · ${result.page_count} page(s)` : ""}
                </p>
                {result.warnings?.map((w: string, i: number) => (
                  <p key={i} className="text-xs text-orange-400 mt-1">{w}</p>
                ))}
              </div>
              <Button icon={<Download size={16} />} onClick={() => triggerDownload(result.job_id)}>
                Download
              </Button>
            </div>
          )}
        </Card>
      )}

      {!uploadedFile && (
        <EmptyState
          icon={<FileText size={28} />}
          title="Upload a PDF to get started"
          description="Then choose from rotate, delete pages, split, or compress."
        />
      )}
    </div>
  );
}
