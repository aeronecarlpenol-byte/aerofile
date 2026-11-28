// UNIFILE — Universal Merge Studio
"use client";
import { useState, useCallback } from "react";
import {
  GitMerge, RotateCw, Trash2, GripVertical,
  Download, AlertTriangle, CheckCircle2, Loader2,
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
import { Button, Card, Badge, SectionHeader, EmptyState, Spinner, ProgressBar } from "@/components/ui";
import { uploadFiles, mergeFiles, triggerDownload } from "@/lib/api";
import { formatBytes, getFileTypeColor, cn } from "@/lib/utils";
import type { UploadedFile, UploadQueueItem, PageOperation } from "@/types";

interface MergeFile extends UploadedFile {
  clientId: string;
  deletedPages: number[];    // 1-based
  pageRotations: Record<number, number>; // page_index → angle
}

export default function MergePage() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [queue, setQueue] = useState<UploadQueueItem[]>([]);
  const [mergeFiles2, setMergeFiles] = useState<MergeFile[]>([]);
  const [merging, setMerging] = useState(false);
  const [result, setResult] = useState<{ jobId: string; pageCount: number; size: number; warnings: string[] } | null>(null);

  const sensors = useSensors(
    useSensor(PointerSensor),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates })
  );

  const handleFiles = useCallback(async (files: File[]) => {
    const newItems: UploadQueueItem[] = files.map((f) => ({
      id: Math.random().toString(36).slice(2),
      file: f,
      status: "uploading",
      progress: 0,
    }));
    setQueue((q) => [...q, ...newItems]);

    for (let i = 0; i < files.length; i++) {
      const item = newItems[i];
      try {
        const res = await uploadFiles([files[i]], sessionId ?? undefined, (pct) => {
          setQueue((q) => q.map((x) => x.id === item.id ? { ...x, progress: pct } : x));
        });

        if (!sessionId) setSessionId(res.session_id);
        const uploaded = res.files[0];

        setQueue((q) => q.map((x) => x.id === item.id
          ? { ...x, status: "done", progress: 100, uploadedMeta: uploaded }
          : x
        ));
        setMergeFiles((mf) => [...mf, {
          ...uploaded,
          clientId: item.id,
          deletedPages: [],
          pageRotations: {},
        }]);
      } catch (err: any) {
        const msg = err?.response?.data?.detail ?? "Upload failed";
        setQueue((q) => q.map((x) => x.id === item.id ? { ...x, status: "error", error: msg } : x));
        toast.error(`Failed: ${files[i].name}`);
      }
    }
  }, [sessionId]);

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    if (over && active.id !== over.id) {
      setMergeFiles((items) => {
        const oldIdx = items.findIndex((x) => x.clientId === active.id);
        const newIdx = items.findIndex((x) => x.clientId === over.id);
        return arrayMove(items, oldIdx, newIdx);
      });
    }
  };

  const removeFile = (clientId: string) => {
    setMergeFiles((f) => f.filter((x) => x.clientId !== clientId));
    setQueue((q) => q.filter((x) => x.id !== clientId));
  };

  const handleMerge = async () => {
    if (!sessionId || mergeFiles2.length === 0) {
      toast.error("No files to merge.");
      return;
    }
    setMerging(true);
    setResult(null);
    try {
      const pageOps: PageOperation[] = [];
      const deletedPages: PageOperation[] = [];

      mergeFiles2.forEach((f) => {
        Object.entries(f.pageRotations).forEach(([pi, angle]) => {
          pageOps.push({ file_id: f.file_id, page_index: parseInt(pi), rotation: angle });
        });
        f.deletedPages.forEach((pg) => {
          deletedPages.push({ file_id: f.file_id, page_index: pg - 1 });
        });
      });

      const res = await mergeFiles({
        session_id: sessionId,
        file_order: mergeFiles2.map((f) => f.file_id),
        page_operations: pageOps,
        output_format: "pdf",
        deleted_pages: deletedPages,
      });

      setResult({
        jobId: res.job_id,
        pageCount: res.page_count ?? 0,
        size: res.size_bytes,
        warnings: res.warnings,
      });
      toast.success("Merge complete!");
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Merge failed.");
    } finally {
      setMerging(false);
    }
  };

  return (
    <div className="p-8 max-w-5xl mx-auto space-y-8 animate-fade-in">
      <SectionHeader
        title="Universal Merge Studio"
        subtitle="Combine any mix of PDF, images, documents, and text files into one PDF."
        action={
          <Badge color="purple">
            <GitMerge size={12} /> Merge
          </Badge>
        }
      />

      {/* Drop Zone */}
      <Card className="p-6">
        <DropZone onFiles={handleFiles} disabled={merging} />
        {queue.length > 0 && (
          <div className="mt-4">
            <UploadQueue
              items={queue}
              onRemove={(id) => {
                setQueue((q) => q.filter((x) => x.id !== id));
                setMergeFiles((f) => f.filter((x) => x.clientId !== id));
              }}
            />
          </div>
        )}
      </Card>

      {/* File order list */}
      {mergeFiles2.length > 0 && (
        <Card className="p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="font-semibold text-slate-100">Merge Order</h3>
              <p className="text-xs text-slate-500 mt-0.5">Drag to reorder</p>
            </div>
            <span className="text-xs text-slate-500">{mergeFiles2.length} file(s)</span>
          </div>
          <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
            <SortableContext items={mergeFiles2.map((f) => f.clientId)} strategy={verticalListSortingStrategy}>
              <div className="space-y-2">
                {mergeFiles2.map((f, idx) => (
                  <SortableMergeItem
                    key={f.clientId}
                    file={f}
                    index={idx}
                    onRemove={() => removeFile(f.clientId)}
                  />
                ))}
              </div>
            </SortableContext>
          </DndContext>
        </Card>
      )}

      {/* Result */}
      {result && (
        <Card className="p-6 border-emerald-500/25 bg-emerald-500/5 animate-slide-up">
          <div className="flex items-start justify-between">
            <div className="flex items-center gap-3">
              <CheckCircle2 size={24} className="text-emerald-400" />
              <div>
                <p className="font-semibold text-slate-100">Merge Complete</p>
                <p className="text-sm text-slate-400 mt-0.5">
                  {result.pageCount} page(s) · {formatBytes(result.size)}
                </p>
              </div>
            </div>
            <Button
              icon={<Download size={16} />}
              onClick={() => triggerDownload(result.jobId, "merged.pdf")}
            >
              Download PDF
            </Button>
          </div>
          {result.warnings.length > 0 && (
            <div className="mt-4 flex items-start gap-2 text-sm text-orange-300 bg-orange-500/10 border border-orange-500/25 rounded-xl px-4 py-3">
              <AlertTriangle size={16} className="mt-0.5 flex-shrink-0" />
              <div>
                <p className="font-medium">Conversion warnings:</p>
                <ul className="mt-1 space-y-0.5 text-xs text-orange-400">
                  {result.warnings.map((w, i) => <li key={i}>• {w}</li>)}
                </ul>
              </div>
            </div>
          )}
        </Card>
      )}

      {/* Action Bar */}
      {mergeFiles2.length > 0 && (
        <div className="flex items-center justify-between gap-4 bg-surface-card border border-surface-border rounded-2xl px-6 py-4">
          <div className="text-sm text-slate-400">
            <span className="font-medium text-slate-200">{mergeFiles2.length}</span> file(s) ready to merge
          </div>
          <div className="flex gap-3">
            <Button variant="secondary" onClick={() => { setMergeFiles([]); setQueue([]); setResult(null); }}>
              Clear All
            </Button>
            <Button
              icon={merging ? <Loader2 size={16} className="animate-spin" /> : <GitMerge size={16} />}
              onClick={handleMerge}
              disabled={merging}
            >
              {merging ? "Merging…" : "Merge to PDF"}
            </Button>
          </div>
        </div>
      )}

      {mergeFiles2.length === 0 && queue.length === 0 && (
        <EmptyState
          icon={<GitMerge size={28} />}
          title="No files yet"
          description="Upload PDF, images, documents, or text files to begin merging."
        />
      )}
    </div>
  );
}

function SortableMergeItem({ file, index, onRemove }: { file: MergeFile; index: number; onRemove: () => void }) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: file.clientId,
  });
  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? 0.5 : 1,
  };
  const color = getFileTypeColor(file.detected_type);
  const ext = file.detected_type.toUpperCase();

  return (
    <div ref={setNodeRef} style={style} className={cn(
      "flex items-center gap-3 bg-surface border border-surface-border rounded-xl px-4 py-3",
      "hover:border-violet-500/30 transition-colors",
      isDragging && "shadow-glow z-50"
    )}>
      <span className="text-xs text-slate-600 font-mono w-5">{index + 1}</span>
      <button {...attributes} {...listeners} className="text-slate-600 hover:text-slate-400 cursor-grab active:cursor-grabbing">
        <GripVertical size={16} />
      </button>
      <div className="w-8 h-8 rounded-lg flex items-center justify-center text-xs font-bold flex-shrink-0"
        style={{ background: color + "22", border: `1px solid ${color}44` }}>
        <span style={{ color }}>{ext.slice(0, 3)}</span>
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-sm text-slate-200 font-medium truncate">{file.original_name}</p>
        <p className="text-xs text-slate-500">
          {formatBytes(file.size_bytes)}
          {file.page_count ? ` · ${file.page_count} page(s)` : ""}
        </p>
      </div>
      <button
        onClick={onRemove}
        className="text-slate-600 hover:text-red-400 transition-colors p-1 rounded-lg hover:bg-red-500/10"
      >
        <Trash2 size={14} />
      </button>
    </div>
  );
}
