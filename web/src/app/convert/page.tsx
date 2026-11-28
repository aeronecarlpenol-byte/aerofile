// AEROFILE — Universal Conversion Engine Workspace
"use client";
import { useState, useEffect, useCallback } from "react";
import {
  RefreshCw, Download, AlertCircle, Trash2, CheckCircle2,
  PackageCheck, RotateCcw, Loader2,
} from "lucide-react";
import toast from "react-hot-toast";

import { DropZone } from "@/components/upload/DropZone";
import { Button, Card, Badge, SectionHeader, EmptyState } from "@/components/ui";
import {
  uploadFiles, convertFile, convertBatch, getConvertCapabilities, triggerDownload,
} from "@/lib/api";
import { formatBytes, getFileTypeColor, cn } from "@/lib/utils";
import type {
  UploadedFile, OutputFormat, ConvertCapabilities, BatchConvertResponse,
} from "@/types";

type ConversionState = "Waiting" | "Preparing" | "Processing" | "Finalizing" | "Completed" | "Failed";

interface ConvertQueueItem {
  id: string;
  file: UploadedFile;
  targetFormat: OutputFormat;
  availableTargets: OutputFormat[];
  status: ConversionState;
  outputFilename?: string;
  outputSize?: number;
  durationMs?: number;
  jobId?: string;
  error?: string;
}

export default function ConvertPage() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [capabilities, setCapabilities] = useState<ConvertCapabilities | null>(null);
  const [items, setItems] = useState<ConvertQueueItem[]>([]);
  const [quality, setQuality] = useState(88);
  const [uploading, setUploading] = useState(false);
  const [converting, setConverting] = useState(false);
  const [batchResult, setBatchResult] = useState<BatchConvertResponse | null>(null);

  useEffect(() => {
    getConvertCapabilities()
      .then(setCapabilities)
      .catch(() => { /* ignore if backend offline */ });
  }, []);

  const getTargetsFor = useCallback((fileType: string): OutputFormat[] => {
    const norm = fileType.toLowerCase() === "jpeg" ? "jpg" : fileType.toLowerCase();
    return capabilities?.matrix[norm] ?? [];
  }, [capabilities]);

  const handleFiles = async (files: File[]) => {
    if (!files.length) return;
    setUploading(true);
    setBatchResult(null);
    let activeSid = sessionId;

    for (const f of files) {
      try {
        const res = await uploadFiles([f], activeSid ?? undefined);
        if (!activeSid) {
          activeSid = res.session_id;
          setSessionId(res.session_id);
        }
        const uploaded = res.files[0];
        const targets = getTargetsFor(uploaded.detected_type);
        setItems((prev) => [
          ...prev,
          {
            id: uploaded.file_id,
            file: uploaded,
            availableTargets: targets,
            targetFormat: targets[0] ?? "pdf",
            status: targets.length > 0 ? "Waiting" : "Failed",
            error: targets.length === 0 ? `No target conversion available for .${uploaded.detected_type.toUpperCase()} in this runtime.` : undefined,
          },
        ]);
      } catch (err: any) {
        toast.error(err?.response?.data?.detail ?? `Failed to upload ${f.name}`);
      }
    }
    setUploading(false);
  };

  const setItemTarget = (id: string, fmt: OutputFormat) => {
    setItems((prev) => prev.map((it) => it.id === id ? { ...it, targetFormat: fmt, status: "Waiting", error: undefined } : it));
  };

  const removeItem = (id: string) => {
    setItems((prev) => prev.filter((it) => it.id !== id));
  };

  const resetAll = () => {
    setItems([]);
    setBatchResult(null);
  };

  const handleConvert = async () => {
    if (!sessionId || items.length === 0) return;
    const eligible = items.filter((it) => it.availableTargets.length > 0);
    if (eligible.length === 0) {
      toast.error("No convertible files in queue.");
      return;
    }

    setConverting(true);
    setBatchResult(null);

    if (eligible.length === 1) {
      const target = eligible[0];
      setItems((prev) => prev.map((it) => it.id === target.id ? { ...it, status: "Preparing", error: undefined } : it));
      try {
        setItems((prev) => prev.map((it) => it.id === target.id ? { ...it, status: "Processing" } : it));
        const res = await convertFile({
          session_id: sessionId,
          file_id: target.file.file_id,
          output_format: target.targetFormat,
          quality,
        });
        setItems((prev) => prev.map((it) => it.id === target.id ? {
          ...it,
          status: "Completed",
          outputFilename: res.output_filename,
          outputSize: res.size_bytes,
          jobId: res.job_id,
        } : it));
        toast.success(`Converted to ${res.output_filename}`);
      } catch (err: any) {
        const msg = err?.response?.data?.detail ?? "Conversion failed.";
        setItems((prev) => prev.map((it) => it.id === target.id ? { ...it, status: "Failed", error: msg } : it));
        toast.error(msg);
      } finally {
        setConverting(false);
      }
      return;
    }

    // Batch conversion
    setItems((prev) => prev.map((it) => it.availableTargets.length > 0 ? { ...it, status: "Processing", error: undefined } : it));
    try {
      const res = await convertBatch({
        session_id: sessionId,
        items: eligible.map((it) => ({
          file_id: it.file.file_id,
          output_format: it.targetFormat,
          quality,
        })),
      });
      setBatchResult(res);
      const byId = new Map(res.results.map((r) => [r.file_id, r]));
      setItems((prev) => prev.map((it) => {
        const r = byId.get(it.file.file_id);
        if (!r) return it;
        return r.status === "completed"
          ? {
              ...it,
              status: "Completed",
              outputFilename: r.output_filename,
              outputSize: r.size_bytes,
              durationMs: r.duration_ms,
              jobId: res.job_id,
            }
          : { ...it, status: "Failed", error: r.error ?? "Conversion failed" };
      }));
      toast.success(`Batch complete: ${res.completed_count} converted.`);
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Batch conversion failed.");
      setItems((prev) => prev.map((it) => ({ ...it, status: "Failed", error: "Batch error" })));
    } finally {
      setConverting(false);
    }
  };

  const needsQuality = items.some((it) => ["jpg", "webp", "pdf"].includes(it.targetFormat));

  return (
    <div className="p-4 sm:p-6 md:p-8 max-w-4xl mx-auto space-y-6 sm:space-y-8 animate-fade-in">
      <SectionHeader
        title="Universal Converter"
        subtitle="Convert images, structured data, markdown, and documents with real format validation and batch ZIP export."
        action={
          <Badge color="blue">
            <RefreshCw size={12} /> {capabilities ? `${capabilities.supported_sources.length} Sources` : "Convert"}
          </Badge>
        }
      />

      {capabilities && (
        <div className="flex flex-wrap items-center gap-1.5 text-[11px] font-mono text-[#8CA0BA] bg-[#0A1120]/70 border border-[#123E78]/50 rounded-xl px-4 py-2.5">
          <span className="text-[#42C8FF] font-semibold mr-1">SUPPORTED INPUTS:</span>
          {capabilities.supported_sources.map((src) => (
            <span key={src} className="px-2 py-0.5 rounded bg-[#05060A] border border-[#123E78]/60 text-[#F1F5F9] uppercase">
              {src}
            </span>
          ))}
        </div>
      )}

      <DropZone onFiles={handleFiles} disabled={uploading || converting} />

      {items.length > 0 ? (
        <div className="space-y-5">
          <div className="flex items-center justify-between">
            <p className="text-xs font-mono text-[#8CA0BA]">
              QUEUE · {items.length} FILE{items.length === 1 ? "" : "S"}
            </p>
            <Button variant="ghost" size="sm" onClick={resetAll} icon={<RotateCcw size={13} />}>
              Clear Queue
            </Button>
          </div>

          <div className="space-y-2.5">
            {items.map((item) => {
              const color = getFileTypeColor(item.file.detected_type);
              return (
                <Card key={item.id} className="p-3.5 sm:p-4 space-y-2.5">
                  <div className="flex flex-wrap sm:flex-nowrap items-center gap-3">
                    <span
                      className="text-[11px] font-mono font-bold uppercase px-2 py-0.5 rounded border"
                      style={{ color, borderColor: `${color}55`, backgroundColor: `${color}15` }}
                    >
                      {item.file.detected_type}
                    </span>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-[#F1F5F9] truncate">{item.file.original_name}</p>
                      <p className="text-xs font-mono text-[#8CA0BA]">
                        {formatBytes(item.file.size_bytes)}
                        {item.outputSize ? ` → ${formatBytes(item.outputSize)}` : ""}
                        {item.durationMs ? ` · ${item.durationMs}ms` : ""}
                      </p>
                    </div>

                    {item.availableTargets.length > 0 && (
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-mono text-[#8CA0BA]">→</span>
                        <select
                          value={item.targetFormat}
                          disabled={converting}
                          onChange={(e) => setItemTarget(item.id, e.target.value as OutputFormat)}
                          className="bg-[#05060A] border border-[#123E78] rounded-lg px-2.5 py-1.5 text-xs font-mono uppercase text-[#F1F5F9]"
                        >
                          {item.availableTargets.map((t) => (
                            <option key={t} value={t}>{t.toUpperCase()}</option>
                          ))}
                        </select>
                      </div>
                    )}

                    <Badge
                      color={
                        item.status === "Completed" ? "green"
                        : item.status === "Failed" ? "red"
                        : item.status === "Processing" || item.status === "Preparing" ? "blue"
                        : "gray"
                      }
                    >
                      {(item.status === "Processing" || item.status === "Preparing") && <Loader2 size={11} className="animate-spin" />}
                      {item.status}
                    </Badge>

                    {item.status === "Completed" && item.jobId && item.outputFilename && (
                      <Button
                        size="sm"
                        onClick={() => triggerDownload(item.jobId!, items.length > 1 ? item.outputFilename : undefined)}
                        icon={<Download size={13} />}
                      >
                        Download
                      </Button>
                    )}

                    <button
                      onClick={() => removeItem(item.id)}
                      disabled={converting}
                      className="p-2 rounded-lg text-[#8CA0BA] hover:text-red-400 hover:bg-red-500/10 disabled:opacity-30"
                      title="Remove"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>

                  {item.error && (
                    <p className="text-xs text-red-300 flex items-center gap-1.5">
                      <AlertCircle size={13} /> {item.error}
                    </p>
                  )}
                </Card>
              );
            })}
          </div>

          {needsQuality && (
            <Card className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <p className="text-xs font-mono text-[#42C8FF] uppercase">Output Quality</p>
                <p className="text-xs text-[#8CA0BA]">Applies to lossy image/PDF targets ({quality}%).</p>
              </div>
              <input
                type="range"
                min={30}
                max={100}
                value={quality}
                onChange={(e) => setQuality(Number(e.target.value))}
                className="w-full sm:w-52 accent-[#1677FF]"
              />
            </Card>
          )}

          <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-end gap-3">
            {batchResult?.zip_download_url && (
              <Button
                variant="secondary"
                className="w-full sm:w-auto"
                onClick={() => triggerDownload(batchResult.job_id, "aerofile_converted_batch.zip")}
                icon={<PackageCheck size={16} />}
              >
                Download All (ZIP)
              </Button>
            )}
            <Button
              size="lg"
              className="w-full sm:w-auto"
              loading={converting}
              disabled={converting || items.every((i) => i.availableTargets.length === 0)}
              onClick={handleConvert}
              icon={<RefreshCw size={16} />}
            >
              {converting ? "Converting..." : items.length > 1 ? `Convert Batch (${items.length})` : "Convert File"}
            </Button>
          </div>
        </div>
      ) : (
        <EmptyState
          icon={<RefreshCw size={24} />}
          title="Drop files to convert"
          description="Supports images, JSON/CSV/XML, Markdown/HTML, TXT→PDF, and PDF→TXT."
        />
      )}
    </div>
  );
}
