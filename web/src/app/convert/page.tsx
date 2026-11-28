// AEROFILE — Phase 04 Universal Conversion Engine Workspace
// Hybrid Privacy-First Architecture: Browser-Local (Zero Upload) + Temporary Server Processing
"use client";
import { useState, useEffect, useCallback, useRef } from "react";
import {
  RefreshCw, Download, AlertCircle, Trash2, CheckCircle2,
  PackageCheck, RotateCcw, Loader2, Monitor, Server, AlertTriangle,
  History, X, Sliders,
} from "lucide-react";
import toast from "react-hot-toast";

import { DropZone } from "@/components/upload/DropZone";
import { Button, Card, Badge, SectionHeader, EmptyState } from "@/components/ui";
import {
  uploadFiles, convertFile, convertBatch, getConvertCapabilities, triggerDownload,
} from "@/lib/api";
import {
  inspectLocalFile,
  canConvertImageLocally,
  convertImageLocally,
  triggerBlobDownload,
  type LocalFormatInfo,
} from "@/lib/localProcessor";
import {
  getConversionHistory,
  addConversionHistory,
  removeConversionHistoryItem,
  clearConversionHistory,
} from "@/lib/history";
import { formatBytes, getFileTypeColor, cn } from "@/lib/utils";
import type {
  UploadedFile, OutputFormat, ConvertCapabilities, BatchConvertResponse, ConversionHistoryEntry,
} from "@/types";

type ConversionState = "Waiting" | "Preparing" | "Processing" | "Finalizing" | "Completed" | "Failed" | "Cancelled";

const LOSSY_TARGETS = new Set(["jpg", "jpeg", "webp", "avif", "mp3", "aac", "ogg", "m4a", "opus", "mp4", "webm", "mov", "avi", "mkv", "gif"]);

interface ConvertQueueItem {
  id: string;
  rawFile: File;
  localInfo: LocalFormatInfo;
  uploaded?: UploadedFile;
  targetFormat: OutputFormat;
  availableTargets: OutputFormat[];
  status: ConversionState;
  processingMode: "local" | "server";
  outputFilename?: string;
  outputSize?: number;
  durationMs?: number;
  jobId?: string;
  localBlob?: Blob;
  error?: string;
}

export default function ConvertPage() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [capabilities, setCapabilities] = useState<ConvertCapabilities | null>(null);
  const [items, setItems] = useState<ConvertQueueItem[]>([]);
  const [quality, setQuality] = useState(88);
  const [resizeWidth, setResizeWidth] = useState("");
  const [resizeHeight, setResizeHeight] = useState("");
  const [preserveAspect, setPreserveAspect] = useState(true);
  const [preserveTransparency, setPreserveTransparency] = useState(true);
  const [preserveMetadata, setPreserveMetadata] = useState(true);
  const [concurrency, setConcurrency] = useState(2);
  const [converting, setConverting] = useState(false);
  const [batchResult, setBatchResult] = useState<BatchConvertResponse | null>(null);
  const [history, setHistory] = useState<ConversionHistoryEntry[]>([]);
  const [showHistory, setShowHistory] = useState(false);

  const controllersRef = useRef<Map<string, AbortController>>(new Map());

  useEffect(() => {
    setHistory(getConversionHistory());
    getConvertCapabilities()
      .then(setCapabilities)
      .catch(() => { /* backend offline — local browser conversions still work */ });
  }, []);

  const getTargetsFor = useCallback((fileType: string): OutputFormat[] => {
    const norm = fileType.toLowerCase() === "jpeg" ? "jpg" : fileType.toLowerCase();
    const serverTargets = capabilities?.matrix[norm];
    if (serverTargets) return serverTargets;
    // Offline fallback for browser-local image & data formats
    if (["png", "jpg", "webp", "bmp", "gif", "ico", "svg"].includes(norm)) {
      return (["webp", "png", "jpg"] as OutputFormat[]).filter((t) => t !== norm);
    }
    return [];
  }, [capabilities]);

  const handleFiles = async (files: File[]) => {
    if (!files.length) return;
    setBatchResult(null);

    const newItems: ConvertQueueItem[] = [];
    for (const f of files) {
      const localInfo = await inspectLocalFile(f);
      const targets = getTargetsFor(localInfo.detectedFormat);
      const defaultTarget = targets[0] ?? "pdf";
      const isLocal = canConvertImageLocally(localInfo.detectedFormat, defaultTarget);

      if (localInfo.mismatchedExtension) {
        toast(`${f.name}: ${localInfo.warnings[0]}`, { icon: "⚠️" });
      }

      newItems.push({
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
        rawFile: f,
        localInfo,
        availableTargets: targets,
        targetFormat: defaultTarget,
        status: targets.length > 0 ? "Waiting" : "Failed",
        processingMode: isLocal ? "local" : "server",
        error: targets.length === 0
          ? `No converter available for .${localInfo.detectedFormat.toUpperCase()} in this runtime.`
          : undefined,
      });
    }
    setItems((prev) => [...prev, ...newItems]);
  };

  const setItemTarget = (id: string, fmt: OutputFormat) => {
    setItems((prev) =>
      prev.map((it) => {
        if (it.id !== id) return it;
        const isLocal = canConvertImageLocally(it.localInfo.detectedFormat, fmt);
        return {
          ...it,
          targetFormat: fmt,
          processingMode: isLocal ? "local" : "server",
          status: "Waiting",
          localBlob: undefined,
          jobId: undefined,
          error: undefined,
        };
      }),
    );
  };

  const applyFormatToAll = (fmt: OutputFormat) => {
    setItems((prev) =>
      prev.map((it) => {
        if (!it.availableTargets.includes(fmt)) return it;
        const isLocal = canConvertImageLocally(it.localInfo.detectedFormat, fmt);
        return {
          ...it,
          targetFormat: fmt,
          processingMode: isLocal ? "local" : "server",
          status: "Waiting",
          localBlob: undefined,
          jobId: undefined,
          error: undefined,
        };
      }),
    );
  };

  const cancelItem = (id: string) => {
    const ctrl = controllersRef.current.get(id);
    if (ctrl) ctrl.abort();
    setItems((prev) => prev.map((it) => it.id === id ? { ...it, status: "Cancelled", error: "Cancelled by user." } : it));
  };

  const removeItem = (id: string) => {
    const ctrl = controllersRef.current.get(id);
    if (ctrl) ctrl.abort();
    setItems((prev) => prev.filter((it) => it.id !== id));
  };

  const resetAll = () => {
    controllersRef.current.forEach((c) => c.abort());
    controllersRef.current.clear();
    setItems([]);
    setBatchResult(null);
  };

  const convertSingleItem = async (item: ConvertQueueItem, activeSid: string | null): Promise<string | null> => {
    const ctrl = new AbortController();
    controllersRef.current.set(item.id, ctrl);

    setItems((prev) => prev.map((it) => it.id === item.id ? { ...it, status: "Preparing", error: undefined } : it));

    try {
      // 1. Browser-Local Zero-Upload path
      if (canConvertImageLocally(item.localInfo.detectedFormat, item.targetFormat)) {
        setItems((prev) => prev.map((it) => it.id === item.id ? { ...it, status: "Processing" } : it));
        const res = await convertImageLocally(item.rawFile, {
          targetFormat: item.targetFormat as "png" | "jpg" | "webp",
          quality,
          width: resizeWidth ? Number(resizeWidth) : undefined,
          height: resizeHeight ? Number(resizeHeight) : undefined,
          preserveAspectRatio: preserveAspect,
          preserveTransparency,
        });
        if (ctrl.signal.aborted) return activeSid;
        setItems((prev) => prev.map((it) => it.id === item.id ? {
          ...it,
          status: "Completed",
          processingMode: "local",
          outputFilename: res.filename,
          outputSize: res.blob.size,
          durationMs: res.durationMs,
          localBlob: res.blob,
        } : it));
        setHistory(addConversionHistory({
          originalFilename: item.rawFile.name,
          outputFilename: res.filename,
          conversionType: `${item.localInfo.detectedFormat.toUpperCase()} → ${item.targetFormat.toUpperCase()}`,
          status: "completed",
          processingMode: "local",
          sizeBytes: res.blob.size,
        }));
        return activeSid;
      }

      // 2. Temporary Server path
      let sid = activeSid;
      let uploaded = item.uploaded;
      if (!uploaded) {
        const upRes = await uploadFiles([item.rawFile], sid ?? undefined);
        sid = upRes.session_id;
        setSessionId(sid);
        uploaded = upRes.files[0];
        setItems((prev) => prev.map((it) => it.id === item.id ? { ...it, uploaded } : it));
      }

      setItems((prev) => prev.map((it) => it.id === item.id ? { ...it, status: "Processing" } : it));
      const res = await convertFile({
        session_id: sid!,
        file_id: uploaded.file_id,
        output_format: item.targetFormat,
        quality,
        width: resizeWidth ? Number(resizeWidth) : undefined,
        height: resizeHeight ? Number(resizeHeight) : undefined,
        preserve_aspect_ratio: preserveAspect,
        preserve_transparency: preserveTransparency,
        preserve_metadata: preserveMetadata,
      }, ctrl.signal);

      setItems((prev) => prev.map((it) => it.id === item.id ? {
        ...it,
        status: "Completed",
        processingMode: "server",
        outputFilename: res.output_filename,
        outputSize: res.size_bytes,
        jobId: res.job_id,
      } : it));
      setHistory(addConversionHistory({
        originalFilename: item.rawFile.name,
        outputFilename: res.output_filename,
        conversionType: `${item.localInfo.detectedFormat.toUpperCase()} → ${item.targetFormat.toUpperCase()}`,
        status: "completed",
        processingMode: "server",
        sizeBytes: res.size_bytes,
      }));
      return sid;
    } catch (err: any) {
      if (ctrl.signal.aborted || err?.name === "CanceledError") return activeSid;
      const msg = err?.response?.data?.detail ?? err?.message ?? "Conversion failed.";
      setItems((prev) => prev.map((it) => it.id === item.id ? { ...it, status: "Failed", error: msg } : it));
      setHistory(addConversionHistory({
        originalFilename: item.rawFile.name,
        outputFilename: "-",
        conversionType: `${item.localInfo.detectedFormat.toUpperCase()} → ${item.targetFormat.toUpperCase()}`,
        status: "failed",
        processingMode: item.processingMode,
      }));
      return activeSid;
    } finally {
      controllersRef.current.delete(item.id);
    }
  };

  const handleConvert = async (onlyFailed = false) => {
    const eligible = items.filter(
      (it) => it.availableTargets.length > 0 && (onlyFailed ? it.status === "Failed" || it.status === "Cancelled" : it.status !== "Completed"),
    );
    if (eligible.length === 0) {
      toast.error("No convertible files pending.");
      return;
    }

    setConverting(true);
    setBatchResult(null);

    // If all eligible are server-only and >1, we can also offer ZIP batch download via /api/convert/batch
    const allServer = eligible.length > 1 && eligible.every((it) => !canConvertImageLocally(it.localInfo.detectedFormat, it.targetFormat));
    if (allServer) {
      try {
        let sid = sessionId;
        const uploadedItems: { item: ConvertQueueItem; uploaded: UploadedFile }[] = [];
        for (const it of eligible) {
          let up = it.uploaded;
          if (!up) {
            const upRes = await uploadFiles([it.rawFile], sid ?? undefined);
            sid = upRes.session_id;
            setSessionId(sid);
            up = upRes.files[0];
          }
          uploadedItems.push({ item: it, uploaded: up });
        }
        setItems((prev) => prev.map((it) => eligible.some((e) => e.id === it.id) ? { ...it, status: "Processing" } : it));
        const res = await convertBatch({
          session_id: sid!,
          items: uploadedItems.map(({ item, uploaded }) => ({
            file_id: uploaded.file_id,
            output_format: item.targetFormat,
            quality,
            width: resizeWidth ? Number(resizeWidth) : undefined,
            height: resizeHeight ? Number(resizeHeight) : undefined,
            preserve_aspect_ratio: preserveAspect,
            preserve_transparency: preserveTransparency,
            preserve_metadata: preserveMetadata,
          })),
        });
        setBatchResult(res);
        const byFid = new Map(res.results.map((r) => [r.file_id, r]));
        setItems((prev) => prev.map((it) => {
          const match = uploadedItems.find((u) => u.item.id === it.id);
          if (!match) return it;
          const r = byFid.get(match.uploaded.file_id);
          if (!r) return it;
          return r.status === "completed"
            ? { ...it, uploaded: match.uploaded, status: "Completed", outputFilename: r.output_filename, outputSize: r.size_bytes, durationMs: r.duration_ms }
            : { ...it, uploaded: match.uploaded, status: "Failed", error: r.error };
        }));
        toast.success(`Batch complete: ${res.completed_count} converted.`);
      } catch (err: any) {
        toast.error(err?.response?.data?.detail ?? "Batch conversion failed.");
      } finally {
        setConverting(false);
      }
      return;
    }

    // Concurrency-bounded worker pool
    let sid = sessionId;
    let idx = 0;
    const workers = Array.from({ length: Math.min(concurrency, eligible.length) }, async () => {
      while (idx < eligible.length) {
        const current = eligible[idx++];
        sid = await convertSingleItem(current, sid);
      }
    });
    await Promise.all(workers);
    setConverting(false);
    toast.success("Conversion queue finished.");
  };

  const hasLossyTarget = items.some((it) => LOSSY_TARGETS.has(it.targetFormat));
  const hasImageInQueue = items.some((it) => it.localInfo.category === "image");
  const commonTargets = items.length > 0
    ? items[0].availableTargets.filter((t) => items.every((it) => it.availableTargets.includes(t)))
    : [];

  return (
    <div className="p-4 sm:p-6 md:p-8 max-w-6xl mx-auto space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <SectionHeader
          title="Universal Conversion Engine"
          subtitle="Privacy-first local browser processing + automatic temporary server fallback. 100% free."
        />
        <div className="flex items-center gap-2">
          <Button variant="secondary" size="sm" onClick={() => setShowHistory((v) => !v)}>
            <History size={14} /> History ({history.length})
          </Button>
          {items.length > 0 && (
            <Button variant="secondary" size="sm" onClick={resetAll}>
              <RotateCcw size={14} /> Clear Queue
            </Button>
          )}
        </div>
      </div>

      {/* Collapsible Local Conversion History */}
      {showHistory && (
        <Card className="p-4 space-y-3 border-[#B9A0E6]/40">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-[#F6F3EF]">Recent Conversion History</h3>
              <p className="text-[11px] text-[#A39BA9]">Stored locally in your browser (metadata only — no files saved).</p>
            </div>
            {history.length > 0 && (
              <button
                type="button"
                onClick={() => { clearConversionHistory(); setHistory([]); }}
                className="text-xs font-mono text-red-400 hover:underline"
              >
                Clear All
              </button>
            )}
          </div>
          {history.length === 0 ? (
            <p className="text-xs text-[#A39BA9]">No conversions recorded yet.</p>
          ) : (
            <div className="max-h-48 overflow-y-auto divide-y divide-[#37333E]/40">
              {history.map((h) => (
                <div key={h.id} className="py-2 flex items-center justify-between gap-3 text-xs">
                  <div className="min-w-0">
                    <p className="text-[#F6F3EF] truncate font-medium">
                      {h.originalFilename} → {h.outputFilename}
                    </p>
                    <p className="text-[11px] font-mono text-[#A39BA9]">
                      {h.conversionType} · {h.processingMode === "local" ? "Browser Local" : "Server Temp"} · {new Date(h.timestamp).toLocaleString()}
                    </p>
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0">
                    <Badge color={h.status === "completed" ? "green" : "orange"}>{h.status}</Badge>
                    <button
                      type="button"
                      onClick={() => setHistory(removeConversionHistoryItem(h.id))}
                      className="text-[#A39BA9] hover:text-red-400"
                      aria-label="Remove history item"
                    >
                      <X size={13} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}

      {/* Upload DropZone */}
      <DropZone onFiles={handleFiles} />

      {items.length === 0 ? (
        <EmptyState
          icon={<RefreshCw size={24} />}
          title="No files in conversion queue"
          description="Drop images, PDFs, documents, spreadsheets, JSON/CSV/TSV/XML, or ZIP/TAR/GZ archives above."
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Queue */}
          <div className="lg:col-span-2 space-y-3">
            {commonTargets.length > 0 && items.length > 1 && (
              <Card className="p-3 flex flex-wrap items-center justify-between gap-3">
                <span className="text-xs font-mono text-[#C5C0CA]">Convert all ({items.length}) to:</span>
                <div className="flex flex-wrap gap-1.5">
                  {commonTargets.slice(0, 8).map((fmt) => (
                    <button
                      key={fmt}
                      type="button"
                      onClick={() => applyFormatToAll(fmt)}
                      className="px-2.5 py-1 rounded-lg bg-[#09090B] border border-[#37333E] hover:border-[#B9A0E6] text-xs font-mono text-[#F6F3EF] uppercase"
                    >
                      {fmt}
                    </button>
                  ))}
                </div>
              </Card>
            )}

            {items.map((it) => (
              <Card key={it.id} className="p-4 space-y-2.5">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className={cn("text-[10px] font-mono font-bold px-2 py-0.5 rounded uppercase", getFileTypeColor(it.localInfo.detectedFormat))}>
                        {it.localInfo.detectedFormat}
                      </span>
                      <p className="text-sm font-medium text-[#F6F3EF] truncate">{it.rawFile.name}</p>
                      <Badge color={it.processingMode === "local" ? "green" : "blue"}>
                        {it.processingMode === "local" ? (
                          <span className="inline-flex items-center gap-1"><Monitor size={10} /> Browser Local</span>
                        ) : (
                          <span className="inline-flex items-center gap-1"><Server size={10} /> Server Temp</span>
                        )}
                      </Badge>
                    </div>
                    <p className="text-[11px] font-mono text-[#A39BA9] mt-1">
                      {formatBytes(it.rawFile.size)} · {it.localInfo.category} · {it.localInfo.mimeType}
                      {it.outputSize ? ` → ${formatBytes(it.outputSize)}` : ""}
                      {it.durationMs ? ` (${it.durationMs} ms)` : ""}
                    </p>
                  </div>

                  <div className="flex items-center gap-2 flex-shrink-0">
                    {it.availableTargets.length > 0 && (
                      <select
                        value={it.targetFormat}
                        onChange={(e) => setItemTarget(it.id, e.target.value as OutputFormat)}
                        disabled={converting && it.status === "Processing"}
                        className="bg-[#09090B] border border-[#37333E] rounded-lg px-2.5 py-1.5 text-xs font-mono text-[#F6F3EF] uppercase"
                      >
                        {it.availableTargets.map((t) => (
                          <option key={t} value={t}>{t.toUpperCase()}</option>
                        ))}
                      </select>
                    )}

                    {it.status === "Processing" && (
                      <Button size="sm" variant="secondary" onClick={() => cancelItem(it.id)}>
                        Cancel
                      </Button>
                    )}

                    {it.status === "Completed" && it.localBlob && it.outputFilename && (
                      <Button size="sm" onClick={() => triggerBlobDownload(it.localBlob!, it.outputFilename!)}>
                        <Download size={13} /> Save
                      </Button>
                    )}

                    {it.status === "Completed" && it.jobId && it.outputFilename && (
                      <Button size="sm" onClick={() => triggerDownload(`/api/download/${it.jobId}`, it.outputFilename!)}>
                        <Download size={13} /> Save
                      </Button>
                    )}

                    <button
                      type="button"
                      onClick={() => removeItem(it.id)}
                      className="p-1.5 rounded-lg text-[#A39BA9] hover:text-red-400 hover:bg-[#1B191F]"
                      aria-label="Remove file"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>

                {it.localInfo.mismatchedExtension && (
                  <p className="text-[11px] font-mono text-amber-400 flex items-center gap-1.5">
                    <AlertTriangle size={12} /> {it.localInfo.warnings[0]}
                  </p>
                )}

                <div className="flex items-center justify-between text-[11px] font-mono">
                  <span className={cn(
                    it.status === "Completed" ? "text-[#34D399]" :
                    it.status === "Failed" ? "text-red-400" :
                    it.status === "Processing" ? "text-[#D3BEF5]" : "text-[#A39BA9]",
                  )}>
                    {it.status === "Processing" && <Loader2 size={11} className="inline mr-1 animate-spin" />}
                    {it.status === "Completed" && <CheckCircle2 size={11} className="inline mr-1" />}
                    {it.status === "Failed" && <AlertCircle size={11} className="inline mr-1" />}
                    Status: {it.status}
                  </span>
                  {it.error && <span className="text-red-400 truncate max-w-md">{it.error}</span>}
                </div>
              </Card>
            ))}
          </div>

          {/* Quality & Concurrency Settings */}
          <div className="space-y-4">
            <Card className="p-5 space-y-4">
              <h3 className="text-sm font-semibold text-[#F6F3EF] flex items-center gap-2">
                <Sliders size={15} className="text-[#B9A0E6]" /> Quality &amp; Batch Controls
              </h3>

              {hasLossyTarget && (
                <div className="bg-amber-500/10 border border-amber-500/40 rounded-xl p-3 text-xs text-amber-300 flex items-start gap-2">
                  <AlertTriangle size={14} className="flex-shrink-0 mt-0.5" />
                  <span>One or more selected output formats use <strong>lossy compression</strong>. Adjust quality below to balance size vs fidelity.</span>
                </div>
              )}

              <div>
                <label className="block text-xs font-mono text-[#C5C0CA] mb-1">
                  Output Quality: {quality}%
                </label>
                <input
                  type="range"
                  min={10}
                  max={100}
                  value={quality}
                  onChange={(e) => setQuality(Number(e.target.value))}
                  className="w-full accent-[#B9A0E6]"
                />
              </div>

              {hasImageInQueue && (
                <div className="space-y-3 pt-2 border-t border-[#37333E]/50">
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="block text-[11px] font-mono text-[#A39BA9] mb-1">Width (px)</label>
                      <input
                        type="number"
                        placeholder="Auto"
                        value={resizeWidth}
                        onChange={(e) => setResizeWidth(e.target.value)}
                        className="w-full bg-[#09090B] border border-[#37333E] rounded-lg px-2.5 py-1.5 text-xs text-[#F6F3EF]"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] font-mono text-[#A39BA9] mb-1">Height (px)</label>
                      <input
                        type="number"
                        placeholder="Auto"
                        value={resizeHeight}
                        onChange={(e) => setResizeHeight(e.target.value)}
                        className="w-full bg-[#09090B] border border-[#37333E] rounded-lg px-2.5 py-1.5 text-xs text-[#F6F3EF]"
                      />
                    </div>
                  </div>
                  <label className="flex items-center gap-2 text-xs text-[#C5C0CA] cursor-pointer">
                    <input type="checkbox" checked={preserveAspect} onChange={(e) => setPreserveAspect(e.target.checked)} className="accent-[#B9A0E6]" />
                    Preserve aspect ratio
                  </label>
                  <label className="flex items-center gap-2 text-xs text-[#C5C0CA] cursor-pointer">
                    <input type="checkbox" checked={preserveTransparency} onChange={(e) => setPreserveTransparency(e.target.checked)} className="accent-[#B9A0E6]" />
                    Preserve transparency (PNG/WEBP)
                  </label>
                  <label className="flex items-center gap-2 text-xs text-[#C5C0CA] cursor-pointer">
                    <input type="checkbox" checked={preserveMetadata} onChange={(e) => setPreserveMetadata(e.target.checked)} className="accent-[#B9A0E6]" />
                    Preserve EXIF metadata (server)
                  </label>
                </div>
              )}

              <div className="pt-2 border-t border-[#37333E]/50">
                <label className="block text-xs font-mono text-[#C5C0CA] mb-1">
                  Batch Concurrency: {concurrency} worker(s)
                </label>
                <input
                  type="range"
                  min={1}
                  max={4}
                  value={concurrency}
                  onChange={(e) => setConcurrency(Number(e.target.value))}
                  className="w-full accent-[#B9A0E6]"
                />
              </div>

              <div className="space-y-2 pt-2">
                <Button className="w-full" onClick={() => handleConvert(false)} disabled={converting}>
                  {converting ? <Loader2 size={15} className="animate-spin" /> : <RefreshCw size={15} />}
                  {converting ? "Converting..." : "Convert Queue"}
                </Button>

                {items.some((it) => it.status === "Failed" || it.status === "Cancelled") && (
                  <Button variant="secondary" className="w-full" onClick={() => handleConvert(true)} disabled={converting}>
                    <RotateCcw size={14} /> Retry Failed
                  </Button>
                )}

                {batchResult?.zip_download_url && (
                  <Button
                    variant="secondary"
                    className="w-full"
                    onClick={() => triggerDownload(batchResult.zip_download_url!, "aerofile_converted_batch.zip")}
                  >
                    <PackageCheck size={15} /> Download All as ZIP
                  </Button>
                )}
              </div>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}
