// AEROFILE — Converter Page
"use client";
import { useState } from "react";
import { RefreshCw, Download, AlertCircle } from "lucide-react";
import toast from "react-hot-toast";

import { DropZone } from "@/components/upload/DropZone";
import { Button, Card, Badge, SectionHeader, EmptyState } from "@/components/ui";
import { uploadFiles, convertFile, triggerDownload } from "@/lib/api";
import { formatBytes, getFileTypeColor } from "@/lib/utils";
import type { UploadedFile, OutputFormat, JobResult } from "@/types";

const FORMAT_OPTIONS: { value: OutputFormat; label: string; desc: string }[] = [
  { value: "pdf",  label: "PDF",  desc: "Universal document format" },
  { value: "png",  label: "PNG",  desc: "Lossless image (page 1)" },
  { value: "jpg",  label: "JPG",  desc: "Compressed image (page 1)" },
];

export default function ConvertPage() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [uploadedFile, setUploadedFile] = useState<UploadedFile | null>(null);
  const [outputFormat, setOutputFormat] = useState<OutputFormat>("pdf");
  const [quality, setQuality] = useState(85);
  const [converting, setConverting] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState<JobResult | null>(null);

  const handleFiles = async (files: File[]) => {
    if (!files.length) return;
    setUploading(true);
    setResult(null);
    try {
      const res = await uploadFiles([files[0]], sessionId ?? undefined);
      setSessionId(res.session_id);
      setUploadedFile(res.files[0]);
      toast.success("File uploaded.");
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleConvert = async () => {
    if (!sessionId || !uploadedFile) return;
    setConverting(true);
    setResult(null);
    try {
      const res = await convertFile({
        session_id: sessionId,
        file_id: uploadedFile.file_id,
        output_format: outputFormat,
        quality,
      });
      setResult(res);
      toast.success("Conversion complete!");
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Conversion failed.");
    } finally {
      setConverting(false);
    }
  };

  return (
    <div className="p-4 sm:p-6 md:p-8 max-w-3xl mx-auto space-y-6 sm:space-y-8 animate-fade-in">
      <SectionHeader
        title="File Converter"
        subtitle="Convert between PDF, images, and document formats."
        action={<Badge color="blue"><RefreshCw size={12} /> Convert</Badge>}
      />

      {/* Upload */}
      <Card className="p-6">
        <h3 className="font-semibold text-slate-200 mb-4">1. Select File</h3>
        <DropZone onFiles={handleFiles} disabled={uploading || converting} compact />
        {uploadedFile && (
          <div className="mt-4 flex items-center gap-3 bg-surface border border-surface-border rounded-xl px-4 py-3">
            <div className="w-9 h-9 rounded-lg flex items-center justify-center text-xs font-bold"
              style={{
                background: getFileTypeColor(uploadedFile.detected_type) + "22",
                border: `1px solid ${getFileTypeColor(uploadedFile.detected_type)}44`,
                color: getFileTypeColor(uploadedFile.detected_type),
              }}>
              {uploadedFile.detected_type.toUpperCase().slice(0, 3)}
            </div>
            <div>
              <p className="text-sm font-medium text-slate-200">{uploadedFile.original_name}</p>
              <p className="text-xs text-slate-500">{formatBytes(uploadedFile.size_bytes)}</p>
            </div>
          </div>
        )}
      </Card>

      {/* Options */}
      {uploadedFile && (
        <Card className="p-6 animate-slide-up">
          <h3 className="font-semibold text-slate-200 mb-4">2. Output Format</h3>
          <div className="grid grid-cols-3 gap-3">
            {FORMAT_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                onClick={() => setOutputFormat(opt.value)}
                className={`p-4 rounded-xl border text-left transition-all ${
                  outputFormat === opt.value
                    ? "border-violet-500 bg-violet-500/10"
                    : "border-surface-border bg-surface hover:border-violet-500/40"
                }`}
              >
                <p className="font-bold text-slate-100">.{opt.label}</p>
                <p className="text-xs text-slate-500 mt-0.5">{opt.desc}</p>
              </button>
            ))}
          </div>
          {outputFormat === "jpg" && (
            <div className="mt-4">
              <label className="text-xs text-slate-400 font-medium">
                JPEG Quality: <span className="text-violet-400">{quality}%</span>
              </label>
              <input
                type="range" min={1} max={100} value={quality}
                onChange={(e) => setQuality(Number(e.target.value))}
                className="w-full mt-2 accent-violet-500"
              />
            </div>
          )}
        </Card>
      )}

      {/* Convert Button */}
      {uploadedFile && (
        <div className="flex justify-end">
          <Button
            onClick={handleConvert}
            loading={converting}
            icon={<RefreshCw size={16} />}
            size="lg"
          >
            {converting ? "Converting…" : `Convert to .${outputFormat.toUpperCase()}`}
          </Button>
        </div>
      )}

      {/* Result */}
      {result && (
        <Card className="p-6 border-emerald-500/25 bg-emerald-500/5 animate-slide-up">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-semibold text-slate-100">Conversion Complete</p>
              <p className="text-sm text-slate-400 mt-0.5">
                {result.output_filename} · {formatBytes(result.size_bytes)}
                {result.page_count ? ` · ${result.page_count} page(s)` : ""}
              </p>
            </div>
            <Button
              icon={<Download size={16} />}
              onClick={() => triggerDownload(result.job_id, result.output_filename)}
            >
              Download
            </Button>
          </div>
          {result.warnings.length > 0 && (
            <div className="mt-4 flex items-start gap-2 text-sm text-orange-300">
              <AlertCircle size={14} className="mt-0.5" />
              <div className="text-xs text-orange-400">
                {result.warnings.map((w, i) => <p key={i}>{w}</p>)}
              </div>
            </div>
          )}
        </Card>
      )}

      {!uploadedFile && (
        <EmptyState
          icon={<RefreshCw size={28} />}
          title="No file selected"
          description="Upload a file above to start converting."
        />
      )}
    </div>
  );
}
