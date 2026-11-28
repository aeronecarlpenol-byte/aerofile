// UNIFILE — Upload Queue Component
"use client";
import { CheckCircle2, XCircle, Loader2, FileText, X } from "lucide-react";
import { cn, formatBytes, getFileTypeColor, getFileTypeLabel } from "@/lib/utils";
import { ProgressBar } from "@/components/ui";
import type { UploadQueueItem } from "@/types";

interface UploadQueueProps {
  items: UploadQueueItem[];
  onRemove?: (id: string) => void;
}

export function UploadQueue({ items, onRemove }: UploadQueueProps) {
  if (!items.length) return null;

  return (
    <div className="space-y-2">
      {items.map((item) => (
        <QueueItem key={item.id} item={item} onRemove={onRemove} />
      ))}
    </div>
  );
}

function QueueItem({ item, onRemove }: { item: UploadQueueItem; onRemove?: (id: string) => void }) {
  const ext = item.file.name.split(".").pop() ?? "";
  const color = getFileTypeColor(ext);

  return (
    <div className={cn(
      "flex items-center gap-3 bg-surface-card border border-surface-border rounded-xl px-4 py-3",
      "transition-all duration-200",
      item.status === "error" && "border-red-500/30 bg-red-500/5",
      item.status === "done" && "border-emerald-500/20",
    )}>
      {/* File icon */}
      <div
        className="w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 text-xs font-bold text-white"
        style={{ background: color + "33", border: `1px solid ${color}44` }}
      >
        <span style={{ color }}>{ext.toUpperCase().slice(0, 3)}</span>
      </div>

      {/* File info */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center justify-between gap-2">
          <p className="text-sm text-slate-200 font-medium truncate">{item.file.name}</p>
          <StatusIcon status={item.status} />
        </div>
        <div className="flex items-center gap-2 mt-1">
          <span className="text-xs text-slate-500">{formatBytes(item.file.size)}</span>
          {item.status === "uploading" && (
            <>
              <span className="text-slate-600">·</span>
              <span className="text-xs text-violet-400">{item.progress}%</span>
            </>
          )}
          {item.status === "error" && (
            <span className="text-xs text-red-400">{item.error}</span>
          )}
        </div>
        {item.status === "uploading" && (
          <ProgressBar value={item.progress} className="mt-1.5" />
        )}
      </div>

      {/* Remove button */}
      {onRemove && item.status !== "uploading" && (
        <button
          onClick={() => onRemove(item.id)}
          className="text-slate-600 hover:text-slate-300 transition-colors p-1 rounded-lg hover:bg-surface-hover"
        >
          <X size={14} />
        </button>
      )}
    </div>
  );
}

function StatusIcon({ status }: { status: UploadQueueItem["status"] }) {
  if (status === "done")     return <CheckCircle2 size={16} className="text-emerald-400 flex-shrink-0" />;
  if (status === "error")    return <XCircle size={16} className="text-red-400 flex-shrink-0" />;
  if (status === "uploading") return <Loader2 size={16} className="animate-spin text-violet-400 flex-shrink-0" />;
  return null;
}
