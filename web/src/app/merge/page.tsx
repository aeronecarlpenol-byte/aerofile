// AEROFILE — Universal Merge Engine Workspace
"use client";
import { useState, useCallback, useEffect } from "react";
import {
  GitMerge, Trash2, GripVertical, ArrowUp, ArrowDown,
  Download, AlertTriangle, CheckCircle2, RotateCcw, Layers, CheckSquare, Square,
} from "lucide-react";
import toast from "react-hot-toast";
import {
  DndContext, closestCenter, KeyboardSensor, PointerSensor,
  useSensor, useSensors, DragEndEvent,
} from "@dnd-kit/core";
import {
  SortableContext, sortableKeyboardCoordinates,
  useSortable, verticalListSortingStrategy, arrayMove,
} from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";

import { DropZone } from "@/components/upload/DropZone";
import { UploadQueue } from "@/components/upload/UploadQueue";
import { Button, Card, Badge, SectionHeader, EmptyState } from "@/components/ui";
import {
  uploadFiles, mergeFiles, validateMerge, getMergeCapabilities,
  deleteSession, triggerDownload,
} from "@/lib/api";
import { formatBytes, getFileTypeColor, cn } from "@/lib/utils";
import type {
  UploadedFile, UploadQueueItem, MergeConfigOptions,
  MergeValidationResult, MergeCapabilities, OutputFormat, JobResult,
} from "@/types";

interface MergeFile extends UploadedFile {
  clientId: string;
}

export default function MergePage() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [queue, setQueue] = useState<UploadQueueItem[]>([]);
  const [filesList, setFilesList] = useState<MergeFile[]>([]);
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [capabilities, setCapabilities] = useState<MergeCapabilities | null>(null);
  const [validation, setValidation] = useState<MergeValidationResult | null>(null);
  const [validating, setValidating] = useState(false);

  const [outputFormat, setOutputFormat] = useState<OutputFormat>("pdf");
  const [options, setOptions] = useState<MergeConfigOptions>({
    preserve_bookmarks: true,
    preserve_metadata: true,
    image_quality: 92,
    image_orientation: "auto",
    image_sizing: "original",
    add_section_breaks: true,
    csv_delimiter: ",",
    worksheet_mode: "separate",
  });

  const [merging, setMerging] = useState(false);
  const [result, setResult] = useState<JobResult | null>(null);

  const sensors = useSensors(
    useSensor(PointerSensor),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates })
  );

  useEffect(() => {
    getMergeCapabilities()
      .then(setCapabilities)
      .catch(() => { /* silent if backend offline */ });
  }, []);

  // Re-run server validation whenever file order or options change
  useEffect(() => {
    if (!sessionId || filesList.length === 0) {
      setValidation(null);
      return;
    }
    let cancelled = false;
    setValidating(true);
    validateMerge({
      session_id: sessionId,
      file_order: filesList.map((f) => f.file_id),
      output_format: outputFormat,
      options,
    })
      .then((res) => {
        if (cancelled) return;
        setValidation(res);
        if (
          res.recommended_output_format &&
          res.supported_output_formats.length > 0 &&
          !res.supported_output_formats.includes(outputFormat)
        ) {
          setOutputFormat(res.recommended_output_format);
        }
      })
      .catch(() => {
        if (!cancelled) setValidation(null);
      })
      .finally(() => {
        if (!cancelled) setValidating(false);
      });
    return () => { cancelled = true; };
  }, [sessionId, filesList, outputFormat, options]);

  const handleFiles = useCallback(async (files: File[]) => {
    const newItems: UploadQueueItem[] = files.map((f) => ({
      id: Math.random().toString(36).slice(2),
      file: f,
      status: "uploading",
      progress: 0,
    }));
    setQueue((q) => [...q, ...newItems]);

    let activeSessionId = sessionId;
    for (let i = 0; i < files.length; i++) {
      const item = newItems[i];
      try {
        const res = await uploadFiles([files[i]], activeSessionId ?? undefined, (pct) => {
          setQueue((q) => q.map((x) => x.id === item.id ? { ...x, progress: pct } : x));
        });
        if (!activeSessionId) {
          activeSessionId = res.session_id;
          setSessionId(res.session_id);
        }
        const uploaded = res.files[0];
        setQueue((q) => q.map((x) => x.id === item.id
          ? { ...x, status: "done", progress: 100, uploadedMeta: uploaded }
          : x
        ));
        setFilesList((mf) => [...mf, { ...uploaded, clientId: item.id }]);
      } catch (err: any) {
        const msg = err?.response?.data?.detail ?? "Upload failed";
        setQueue((q) => q.map((x) => x.id === item.id ? { ...x, status: "error", error: String(msg) } : x));
        toast.error(`Failed: ${files[i].name}`);
      }
    }
  }, [sessionId]);

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    if (over && active.id !== over.id) {
      setFilesList((items) => {
        const oldIdx = items.findIndex((x) => x.clientId === active.id);
        const newIdx = items.findIndex((x) => x.clientId === over.id);
        return arrayMove(items, oldIdx, newIdx);
      });
    }
  };

  const moveItem = (index: number, delta: -1 | 1) => {
    const target = index + delta;
    if (target < 0 || target >= filesList.length) return;
    setFilesList((items) => arrayMove(items, index, target));
  };

  const removeFile = (clientId: string) => {
    setFilesList((f) => f.filter((x) => x.clientId !== clientId));
    setQueue((q) => q.filter((x) => x.id !== clientId));
    setSelectedIds((prev) => {
      const next = new Set(prev);
      next.delete(clientId);
      return next;
    });
  };

  const toggleSelect = (clientId: string) => {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(clientId)) next.delete(clientId);
      else next.add(clientId);
      return next;
    });
  };

  const toggleSelectAll = () => {
    if (selectedIds.size === filesList.length) {
      setSelectedIds(new Set());
    } else {
      setSelectedIds(new Set(filesList.map((f) => f.clientId)));
    }
  };

  const removeSelected = () => {
    if (selectedIds.size === 0) return;
    setFilesList((f) => f.filter((x) => !selectedIds.has(x.clientId)));
    setQueue((q) => q.filter((x) => !selectedIds.has(x.id)));
    setSelectedIds(new Set());
  };

  const clearQueue = async () => {
    if (sessionId) {
      try { await deleteSession(sessionId); } catch { /* ignore */ }
    }
    setSessionId(null);
    setFilesList([]);
    setQueue([]);
    setSelectedIds(new Set());
    setValidation(null);
    setResult(null);
  };

  const keepOnlyGroup = (fileIds: string[], recFormat: OutputFormat) => {
    const allowed = new Set(fileIds);
    setFilesList((prev) => prev.filter((f) => allowed.has(f.file_id)));
    setOutputFormat(recFormat);
    toast.success(`Filtered queue to compatible ${recFormat.toUpperCase()} group.`);
  };

  const handleMerge = async () => {
    if (!sessionId || filesList.length === 0) {
      toast.error("No files in queue to merge.");
      return;
    }
    setMerging(true);
    setResult(null);
    try {
      const res = await mergeFiles({
        session_id: sessionId,
        file_order: filesList.map((f) => f.file_id),
        page_operations: [],
        output_format: outputFormat,
        deleted_pages: [],
        options,
      });
      setResult(res);
      toast.success(`Merged into ${res.output_filename}!`);
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Merge failed.");
    } finally {
      setMerging(false);
    }
  };

  const handlerName = validation?.handler_name;
  const canMerge = Boolean(filesList.length > 0 && validation?.valid && !merging && !validating);

  return (
    <div className="p-4 sm:p-6 md:p-8 max-w-5xl mx-auto space-y-5 sm:space-y-6 animate-fade-in">
      <SectionHeader
        title="Universal Merge Engine"
        subtitle="Format-aware merging that preserves structure, quality, and order across compatible files."
        action={
          <Badge color="blue">
            <GitMerge size={12} /> {capabilities ? `${capabilities.enabled_formats.length} Formats Ready` : "Merge"}
          </Badge>
        }
      />

      {capabilities && (
        <div className="flex flex-wrap items-center gap-2 text-xs font-mono text-[#8CA0BA] bg-[#0A1120]/70 border border-[#123E78]/50 rounded-xl px-4 py-2.5">
          <span className="text-[#42C8FF] font-semibold">ACTIVE FORMATS:</span>
          {capabilities.enabled_formats.map((fmt) => (
            <span key={fmt} className="px-2 py-0.5 rounded bg-[#05060A] border border-[#123E78]/60 text-[#F1F5F9] uppercase">
              {fmt}
            </span>
          ))}
        </div>
      )}

      <DropZone onFiles={handleFiles} />

      {queue.some((q) => q.status !== "done") && <UploadQueue items={queue} />}

      {filesList.length > 0 ? (
        <div className="space-y-5">
          {/* Queue Controls */}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <button
                onClick={toggleSelectAll}
                className="inline-flex items-center gap-1.5 text-xs font-mono text-[#8CA0BA] hover:text-[#42C8FF] transition-colors"
              >
                {selectedIds.size === filesList.length
                  ? <CheckSquare size={15} className="text-[#42C8FF]" />
                  : <Square size={15} />}
                Select All ({filesList.length})
              </button>
              {selectedIds.size > 0 && (
                <Button variant="ghost" size="sm" onClick={removeSelected} icon={<Trash2 size={13} />}>
                  Remove Selected ({selectedIds.size})
                </Button>
              )}
            </div>
            <Button variant="ghost" size="sm" onClick={clearQueue} icon={<Trash2 size={13} />}>
              Clear Queue
            </Button>
          </div>

          {/* Sortable File Queue */}
          <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
            <SortableContext items={filesList.map((f) => f.clientId)} strategy={verticalListSortingStrategy}>
              <div className="space-y-2.5">
                {filesList.map((file, idx) => (
                  <SortableMergeRow
                    key={file.clientId}
                    file={file}
                    index={idx}
                    total={filesList.length}
                    selected={selectedIds.has(file.clientId)}
                    onToggleSelect={() => toggleSelect(file.clientId)}
                    onMoveUp={() => moveItem(idx, -1)}
                    onMoveDown={() => moveItem(idx, 1)}
                    onRemove={() => removeFile(file.clientId)}
                  />
                ))}
              </div>
            </SortableContext>
          </DndContext>

          {/* Validation & Compatible Groups Feedback */}
          {validation && (validation.errors.length > 0 || validation.warnings.length > 0) && (
            <Card className="p-4 space-y-3">
              {validation.errors.map((err, i) => (
                <div key={i} className="flex items-start gap-2.5 text-sm text-red-300">
                  <AlertTriangle size={16} className="text-red-400 mt-0.5 flex-shrink-0" />
                  <span>{err}</span>
                </div>
              ))}
              {validation.warnings.map((w, i) => (
                <div key={i} className="flex items-start gap-2.5 text-xs text-amber-300">
                  <AlertTriangle size={14} className="text-amber-400 mt-0.5 flex-shrink-0" />
                  <span>{w}</span>
                </div>
              ))}
              {validation.groups.length > 1 && (
                <div className="pt-2 border-t border-[#123E78]/40 space-y-2">
                  <p className="text-xs font-mono text-[#42C8FF] flex items-center gap-1.5">
                    <Layers size={13} /> COMPATIBLE MERGE GROUPS DETECTED:
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {validation.groups.map((g) => (
                      <button
                        key={g.group_id}
                        onClick={() => keepOnlyGroup(g.file_ids, g.recommended_output_format)}
                        className="text-xs bg-[#0D1729] hover:bg-[#123E78]/50 border border-[#123E78] text-[#F1F5F9] px-3 py-1.5 rounded-lg transition-colors"
                      >
                        Use {g.handler_name.toUpperCase()} group ({g.file_ids.length} files → .{g.recommended_output_format})
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </Card>
          )}

          {/* Format-Specific Merge Configuration */}
          {validation?.valid && (
            <Card className="p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-xs font-mono uppercase tracking-wider text-[#42C8FF]">
                    Merge Configuration · {handlerName?.toUpperCase()}
                  </p>
                  <p className="text-xs text-[#8CA0BA] mt-0.5">
                    Tailored settings for the detected format group.
                  </p>
                </div>
                {validation.supported_output_formats.length > 1 && (
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-mono text-[#8CA0BA]">Output:</span>
                    {validation.supported_output_formats.map((fmt) => (
                      <button
                        key={fmt}
                        onClick={() => setOutputFormat(fmt)}
                        className={cn(
                          "px-3 py-1 rounded-lg text-xs font-mono uppercase border transition-colors",
                          outputFormat === fmt
                            ? "bg-[#1677FF] border-[#42C8FF] text-white"
                            : "bg-[#05060A] border-[#123E78] text-[#8CA0BA] hover:text-[#F1F5F9]"
                        )}
                      >
                        {fmt}
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {/* PDF options */}
              {handlerName === "pdf" && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
                  <label className="flex items-center gap-2.5 bg-[#05060A]/60 border border-[#123E78]/50 rounded-lg px-3 py-2.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(options.preserve_bookmarks)}
                      onChange={(e) => setOptions((o) => ({ ...o, preserve_bookmarks: e.target.checked }))}
                      className="accent-[#1677FF]"
                    />
                    <span className="text-[#F1F5F9] text-xs">Preserve bookmarks &amp; outlines</span>
                  </label>
                  <label className="flex items-center gap-2.5 bg-[#05060A]/60 border border-[#123E78]/50 rounded-lg px-3 py-2.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={Boolean(options.preserve_metadata)}
                      onChange={(e) => setOptions((o) => ({ ...o, preserve_metadata: e.target.checked }))}
                      className="accent-[#1677FF]"
                    />
                    <span className="text-[#F1F5F9] text-xs">Preserve source document metadata</span>
                  </label>
                </div>
              )}

              {/* Image options */}
              {handlerName === "image" && (
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                  <div className="bg-[#05060A]/60 border border-[#123E78]/50 rounded-lg p-3 space-y-1.5">
                    <div className="flex justify-between font-mono text-[#8CA0BA]">
                      <span>Quality</span>
                      <span className="text-[#42C8FF]">{options.image_quality}%</span>
                    </div>
                    <input
                      type="range" min={50} max={100}
                      value={options.image_quality ?? 92}
                      onChange={(e) => setOptions((o) => ({ ...o, image_quality: Number(e.target.value) }))}
                      className="w-full accent-[#1677FF]"
                    />
                  </div>
                  <div className="bg-[#05060A]/60 border border-[#123E78]/50 rounded-lg p-3 space-y-1.5">
                    <span className="font-mono text-[#8CA0BA] block">Orientation</span>
                    <select
                      value={options.image_orientation}
                      onChange={(e) => setOptions((o) => ({ ...o, image_orientation: e.target.value as any }))}
                      className="w-full bg-[#0A1120] border border-[#123E78] rounded-md px-2 py-1 text-[#F1F5F9]"
                    >
                      <option value="auto">Auto (Preserve Original)</option>
                      <option value="portrait">Force Portrait</option>
                      <option value="landscape">Force Landscape</option>
                    </select>
                  </div>
                  <div className="bg-[#05060A]/60 border border-[#123E78]/50 rounded-lg p-3 space-y-1.5">
                    <span className="font-mono text-[#8CA0BA] block">Dimensions</span>
                    <select
                      value={options.image_sizing}
                      onChange={(e) => setOptions((o) => ({ ...o, image_sizing: e.target.value as any }))}
                      className="w-full bg-[#0A1120] border border-[#123E78] rounded-md px-2 py-1 text-[#F1F5F9]"
                    >
                      <option value="original">Original Aspect &amp; Size</option>
                      <option value="fit_a4">Fit to A4 Canvas</option>
                      <option value="match_first">Match First Image</option>
                    </select>
                  </div>
                </div>
              )}

              {/* Document options */}
              {handlerName === "document" && (
                <label className="flex items-center gap-2.5 bg-[#05060A]/60 border border-[#123E78]/50 rounded-lg px-3 py-2.5 cursor-pointer text-xs">
                  <input
                    type="checkbox"
                    checked={Boolean(options.add_section_breaks)}
                    onChange={(e) => setOptions((o) => ({ ...o, add_section_breaks: e.target.checked }))}
                    className="accent-[#1677FF]"
                  />
                  <span className="text-[#F1F5F9]">Insert section / page breaks between merged documents</span>
                </label>
              )}

              {/* Spreadsheet options */}
              {handlerName === "spreadsheet" && (
                <div className="flex items-center gap-3 text-xs">
                  <span className="font-mono text-[#8CA0BA]">CSV Delimiter:</span>
                  {[{ label: "Comma (,)", val: "," }, { label: "Semicolon (;)", val: ";" }, { label: "Tab (\\t)", val: "\t" }].map((d) => (
                    <button
                      key={d.label}
                      onClick={() => setOptions((o) => ({ ...o, csv_delimiter: d.val }))}
                      className={cn(
                        "px-2.5 py-1 rounded-md border font-mono",
                        options.csv_delimiter === d.val
                          ? "bg-[#1677FF] border-[#42C8FF] text-white"
                          : "bg-[#05060A] border-[#123E78] text-[#8CA0BA]"
                      )}
                    >
                      {d.label}
                    </button>
                  ))}
                </div>
              )}
            </Card>
          )}

          {/* Primary Merge Action */}
          <div className="flex items-center justify-end gap-3">
            <Button
              size="lg"
              className="w-full sm:w-auto"
              loading={merging}
              disabled={!canMerge}
              onClick={handleMerge}
              icon={<GitMerge size={16} />}
            >
              {merging ? "Merging..." : `Merge ${filesList.length} File${filesList.length === 1 ? "" : "s"} → .${outputFormat.toUpperCase()}`}
            </Button>
          </div>
        </div>
      ) : (
        <EmptyState
          icon={<GitMerge size={24} />}
          title="No files queued for merging"
          description="Upload compatible files above (up to 2 GB each) to reorder, configure, and merge."
        />
      )}

      {/* Result Card */}
      {result && (
        <Card className="p-6 border-[#42C8FF]/40 bg-[#0A1120] space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-[#10B981]/15 border border-[#10B981]/30 flex items-center justify-center text-[#34D399]">
                <CheckCircle2 size={20} />
              </div>
              <div>
                <p className="font-semibold text-[#F1F5F9]">{result.output_filename}</p>
                <p className="text-xs font-mono text-[#8CA0BA]">
                  {result.output_format.toUpperCase()} · {formatBytes(result.size_bytes)}
                  {result.page_count ? ` · ${result.page_count} page(s)` : ""}
                </p>
              </div>
            </div>
            <div className="flex flex-col sm:flex-row w-full sm:w-auto items-stretch sm:items-center gap-2.5">
              <Button variant="secondary" size="sm" className="w-full sm:w-auto" onClick={clearQueue} icon={<RotateCcw size={14} />}>
                Merge Again
              </Button>
              <Button
                size="md"
                className="w-full sm:w-auto"
                onClick={() => triggerDownload(result.job_id, result.output_filename)}
                icon={<Download size={15} />}
              >
                Download
              </Button>
            </div>
          </div>

          {result.warnings.length > 0 && (
            <div className="border-t border-[#123E78]/40 pt-3 space-y-1">
              {result.warnings.map((w, i) => (
                <p key={i} className="text-xs text-amber-300 flex items-center gap-1.5">
                  <AlertTriangle size={12} /> {w}
                </p>
              ))}
            </div>
          )}
        </Card>
      )}
    </div>
  );
}

function SortableMergeRow({
  file, index, total, selected, onToggleSelect, onMoveUp, onMoveDown, onRemove,
}: {
  file: MergeFile;
  index: number;
  total: number;
  selected: boolean;
  onToggleSelect: () => void;
  onMoveUp: () => void;
  onMoveDown: () => void;
  onRemove: () => void;
}) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: file.clientId,
  });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
  };

  const color = getFileTypeColor(file.detected_type);

  return (
    <div
      ref={setNodeRef}
      style={style}
      className={cn(
        "flex flex-wrap sm:flex-nowrap items-center gap-2.5 sm:gap-3 p-3 sm:p-3.5 rounded-xl bg-[#0A1120] border transition-colors",
        selected ? "border-[#42C8FF]/60" : "border-[#123E78]/60",
        isDragging && "opacity-60 shadow-glow"
      )}
    >
      <input
        type="checkbox"
        checked={selected}
        onChange={onToggleSelect}
        aria-label={`Select ${file.original_name}`}
        className="accent-[#1677FF] cursor-pointer w-4 h-4"
      />

      <button
        {...attributes}
        {...listeners}
        className="text-[#8CA0BA] hover:text-[#F1F5F9] cursor-grab active:cursor-grabbing p-1.5 touch-none"
        title="Drag to reorder"
      >
        <GripVertical size={16} />
      </button>

      <span className="text-xs font-mono text-[#42C8FF] w-7">
        #{String(index + 1).padStart(2, "0")}
      </span>

      <span
        className="text-[11px] font-mono font-bold uppercase px-2 py-0.5 rounded border"
        style={{
          color,
          borderColor: `${color}55`,
          backgroundColor: `${color}15`,
        }}
      >
        {file.detected_type}
      </span>

      <div className="flex items-center gap-1 ml-auto sm:order-last">
        <button
          onClick={onMoveUp}
          disabled={index === 0}
          className="p-2 rounded-lg text-[#8CA0BA] hover:text-[#F1F5F9] hover:bg-[#0E1A32] disabled:opacity-30"
          title="Move up"
        >
          <ArrowUp size={15} />
        </button>
        <button
          onClick={onMoveDown}
          disabled={index === total - 1}
          className="p-2 rounded-lg text-[#8CA0BA] hover:text-[#F1F5F9] hover:bg-[#0E1A32] disabled:opacity-30"
          title="Move down"
        >
          <ArrowDown size={15} />
        </button>
        <button
          onClick={onRemove}
          className="p-2 rounded-lg text-[#8CA0BA] hover:text-red-400 hover:bg-red-500/10"
          title="Remove file"
        >
          <Trash2 size={15} />
        </button>
      </div>

      <div className="w-full sm:w-auto sm:flex-1 min-w-0 pl-1 sm:pl-0">
        <p className="text-sm font-medium text-[#F1F5F9] truncate">{file.original_name}</p>
        <p className="text-xs font-mono text-[#8CA0BA]">
          {formatBytes(file.size_bytes)}
          {file.page_count ? ` · ${file.page_count} page(s)` : ""}
        </p>
      </div>
    </div>
  );
}
