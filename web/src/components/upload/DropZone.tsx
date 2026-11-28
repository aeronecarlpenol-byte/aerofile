// UNIFILE — Upload Drop Zone Component
"use client";
import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { Upload, FileText, AlertCircle } from "lucide-react";
import { cn, SUPPORTED_MIME_TYPES, SUPPORTED_EXTENSIONS } from "@/lib/utils";

interface DropZoneProps {
  onFiles: (files: File[]) => void;
  disabled?: boolean;
  className?: string;
  compact?: boolean;
}

export function DropZone({ onFiles, disabled, className, compact }: DropZoneProps) {
  const [rejected, setRejected] = useState<string[]>([]);

  const onDrop = useCallback(
    (accepted: File[], fileRejections: any[]) => {
      setRejected(fileRejections.map((r) => r.file.name));
      if (accepted.length) onFiles(accepted);
      setTimeout(() => setRejected([]), 4000);
    },
    [onFiles]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    disabled,
    accept: SUPPORTED_MIME_TYPES.reduce((acc, m) => ({ ...acc, [m]: [] }), {}),
    maxSize: 100 * 1024 * 1024,
  });

  return (
    <div className={cn("space-y-2", className)}>
      <div
        {...getRootProps()}
        className={cn(
          "border-2 border-dashed rounded-2xl transition-all duration-300 cursor-pointer",
          "border-surface-border hover:border-violet-500/60 hover:bg-violet-500/5",
          isDragActive && "border-violet-500 bg-violet-500/10 scale-[1.01]",
          disabled && "opacity-40 cursor-not-allowed pointer-events-none",
          compact ? "p-6" : "p-12"
        )}
      >
        <input {...getInputProps()} />
        <div className="flex flex-col items-center gap-3 text-center">
          <div className={cn(
            "rounded-2xl border border-surface-border flex items-center justify-center",
            "transition-colors",
            isDragActive ? "bg-violet-500/20 border-violet-500/50 text-violet-400" : "bg-surface-card text-slate-500",
            compact ? "w-12 h-12" : "w-16 h-16"
          )}>
            <Upload size={compact ? 20 : 28} />
          </div>
          {!compact && (
            <>
              <div>
                <p className="text-slate-200 font-semibold text-lg">
                  {isDragActive ? "Drop files here" : "Drag & drop files"}
                </p>
                <p className="text-slate-400 text-sm mt-1">
                  or <span className="text-violet-400 font-medium">click to browse</span>
                </p>
              </div>
              <div className="flex flex-wrap gap-1.5 justify-center max-w-sm">
                {["PDF", "PNG", "JPG", "DOCX", "PPTX", "TXT"].map((ext) => (
                  <span key={ext} className="text-xs bg-surface-card border border-surface-border text-slate-400 px-2 py-0.5 rounded-md">
                    {ext}
                  </span>
                ))}
                <span className="text-xs text-slate-500">+ more</span>
              </div>
              <p className="text-slate-500 text-xs">Max 100 MB per file</p>
            </>
          )}
          {compact && (
            <p className="text-slate-400 text-sm">
              {isDragActive ? "Drop files" : "Click or drag files"}
            </p>
          )}
        </div>
      </div>

      {rejected.length > 0 && (
        <div className="flex items-start gap-2 bg-red-500/10 border border-red-500/25 rounded-xl px-4 py-3 text-sm text-red-300">
          <AlertCircle size={16} className="mt-0.5 flex-shrink-0" />
          <div>
            <p className="font-medium">Rejected files (unsupported format or too large):</p>
            <ul className="text-xs mt-1 space-y-0.5 text-red-400">
              {rejected.map((n) => <li key={n}>• {n}</li>)}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
