// UNIFILE — File Manager Page
"use client";
import { useState } from "react";
import {
  FolderOpen, Upload, Eye, Download, Trash2,
  RefreshCw, FileText, Image,
} from "lucide-react";
import toast from "react-hot-toast";

import { DropZone } from "@/components/upload/DropZone";
import { Button, Card, Badge, SectionHeader, EmptyState, Spinner } from "@/components/ui";
import { uploadFiles, triggerDownload, deleteSession, getPreviewUrl } from "@/lib/api";
import { formatBytes, getFileTypeColor, truncateFilename } from "@/lib/utils";
import type { UploadedFile, SessionInfo } from "@/types";

export default function FilesPage() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [files, setFiles] = useState<UploadedFile[]>([]);
  const [uploading, setUploading] = useState(false);
  const [previewFile, setPreviewFile] = useState<{ file: UploadedFile; page: number } | null>(null);

  const handleFiles = async (newFiles: File[]) => {
    setUploading(true);
    try {
      const res = await uploadFiles(newFiles, sessionId ?? undefined);
      if (!sessionId) setSessionId(res.session_id);
      setFiles((f) => [...f, ...res.files]);
      toast.success(`${res.files.length} file(s) added.`);
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const removeFile = (fileId: string) => {
    setFiles((f) => f.filter((x) => x.file_id !== fileId));
  };

  const clearAll = async () => {
    if (!sessionId) return;
    try {
      await deleteSession(sessionId);
      setSessionId(null);
      setFiles([]);
      setPreviewFile(null);
      toast.success("Session cleared.");
    } catch {
      toast.error("Failed to clear session.");
    }
  };

  return (
    <div className="p-8 max-w-5xl mx-auto space-y-8 animate-fade-in">
      <SectionHeader
        title="File Manager"
        subtitle="Upload, preview, and manage your files."
        action={
          files.length > 0
            ? <Button variant="ghost" size="sm" icon={<Trash2 size={14} />} onClick={clearAll}>Clear All</Button>
            : undefined
        }
      />

      <Card className="p-6">
        <DropZone onFiles={handleFiles} disabled={uploading} compact />
        {uploading && (
          <div className="flex items-center gap-2 mt-3 text-sm text-slate-400">
            <Spinner size={16} /> Uploading…
          </div>
        )}
      </Card>

      {files.length > 0 ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {files.map((file) => (
            <FileCard
              key={file.file_id}
              file={file}
              sessionId={sessionId!}
              onRemove={() => removeFile(file.file_id)}
              onPreview={() => setPreviewFile({ file, page: 0 })}
            />
          ))}
        </div>
      ) : (
        <EmptyState
          icon={<FolderOpen size={28} />}
          title="No files yet"
          description="Upload files above to start managing them."
        />
      )}

      {/* Preview Modal */}
      {previewFile && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm"
          onClick={() => setPreviewFile(null)}
        >
          <div
            className="bg-surface-card border border-surface-border rounded-2xl p-6 max-w-2xl w-full mx-4 shadow-card"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between mb-4">
              <div>
                <p className="font-semibold text-slate-100">{previewFile.file.original_name}</p>
                <p className="text-xs text-slate-500">
                  Page {previewFile.page + 1}
                  {previewFile.file.page_count ? ` of ${previewFile.file.page_count}` : ""}
                </p>
              </div>
              <Button variant="ghost" size="sm" onClick={() => setPreviewFile(null)}>✕</Button>
            </div>
            <div className="rounded-xl overflow-hidden bg-surface border border-surface-border flex items-center justify-center min-h-64">
              <img
                src={getPreviewUrl(sessionId!, previewFile.file.file_id, previewFile.page)}
                alt={`Page ${previewFile.page + 1}`}
                className="max-w-full max-h-[60vh] object-contain"
                onError={(e) => { (e.target as HTMLImageElement).style.display = "none"; }}
              />
            </div>
            <div className="flex items-center justify-between mt-4">
              <div className="flex gap-2">
                <Button
                  variant="secondary" size="sm"
                  disabled={previewFile.page === 0}
                  onClick={() => setPreviewFile((p) => p ? { ...p, page: p.page - 1 } : p)}
                >← Prev</Button>
                <Button
                  variant="secondary" size="sm"
                  disabled={previewFile.file.page_count
                    ? previewFile.page >= previewFile.file.page_count - 1
                    : true}
                  onClick={() => setPreviewFile((p) => p ? { ...p, page: p.page + 1 } : p)}
                >Next →</Button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function FileCard({
  file, sessionId, onRemove, onPreview,
}: {
  file: UploadedFile;
  sessionId: string;
  onRemove: () => void;
  onPreview: () => void;
}) {
  const color = getFileTypeColor(file.detected_type);
  const isPdf = file.detected_type === "pdf";
  const isImage = ["png", "jpg", "jpeg", "webp", "bmp", "gif", "tiff"].includes(file.detected_type);
  const canPreview = isPdf || isImage;

  return (
    <Card className="p-4 hover:border-violet-500/30 transition-colors group">
      <div className="flex items-start justify-between mb-3">
        <div
          className="w-10 h-10 rounded-xl flex items-center justify-center text-xs font-bold"
          style={{ background: color + "22", border: `1px solid ${color}44`, color }}
        >
          {file.detected_type.toUpperCase().slice(0, 3)}
        </div>
        <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
          {canPreview && (
            <button
              onClick={onPreview}
              className="p-1.5 rounded-lg text-slate-500 hover:text-slate-200 hover:bg-surface-hover"
            >
              <Eye size={14} />
            </button>
          )}
          <button
            onClick={onRemove}
            className="p-1.5 rounded-lg text-slate-500 hover:text-red-400 hover:bg-red-500/10"
          >
            <Trash2 size={14} />
          </button>
        </div>
      </div>
      <p className="text-sm font-medium text-slate-200 truncate" title={file.original_name}>
        {truncateFilename(file.original_name)}
      </p>
      <div className="flex items-center gap-2 mt-1">
        <span className="text-xs text-slate-500">{formatBytes(file.size_bytes)}</span>
        {file.page_count && (
          <span className="text-xs text-slate-600">· {file.page_count}p</span>
        )}
      </div>
      <p className="text-[10px] text-slate-600 mt-2 font-mono truncate">{file.file_id.slice(0, 16)}…</p>
    </Card>
  );
}
