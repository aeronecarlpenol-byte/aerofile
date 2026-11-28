// AEROFILE — TypeScript type definitions

export type FileType =
  | "pdf" | "png" | "jpg" | "jpeg" | "webp"
  | "bmp" | "gif" | "tiff" | "docx" | "doc"
  | "pptx" | "ppt" | "txt" | "rtf" | "odt" | "odp";

export type OutputFormat = "pdf" | "docx" | "txt" | "png" | "jpg";

export interface UploadedFile {
  file_id: string;
  original_name: string;
  detected_type: FileType;
  size_bytes: number;
  page_count?: number;
  uploaded_at: string;
}

export interface SessionInfo {
  session_id: string;
  files: UploadedFile[];
  total_size_bytes: number;
  created_at: string;
  expires_at: string;
}

export interface UploadResponse {
  session_id: string;
  files: UploadedFile[];
  message: string;
}

export interface JobResult {
  job_id: string;
  status: string;
  output_filename: string;
  output_format: string;
  size_bytes: number;
  page_count?: number;
  download_url: string;
  warnings: string[];
}

export interface PageOperation {
  file_id: string;
  page_index: number; // 0-based
  rotation?: number;  // 0, 90, 180, 270
}

export interface MergeRequest {
  session_id: string;
  file_order: string[];
  page_operations: PageOperation[];
  output_format: OutputFormat;
  deleted_pages: PageOperation[];
}

export interface ConvertRequest {
  session_id: string;
  file_id: string;
  output_format: OutputFormat;
  quality?: number;
}

export interface SplitRequest {
  session_id: string;
  file_id: string;
  split_at_pages: number[]; // 1-based
}

export interface CompressRequest {
  session_id: string;
  file_id: string;
  quality?: number;
}

export interface RotateRequest {
  session_id: string;
  file_id: string;
  pages: number[];  // 1-based; [] = all
  angle: 90 | 180 | 270;
}

export interface DeletePagesRequest {
  session_id: string;
  file_id: string;
  pages: number[];  // 1-based
}

export type UploadStatus = "idle" | "uploading" | "done" | "error";

export interface UploadQueueItem {
  id: string;
  file: File;
  status: UploadStatus;
  progress: number;
  uploadedMeta?: UploadedFile;
  error?: string;
}

// File icon color mapping
export const FILE_TYPE_COLORS: Record<string, string> = {
  pdf:   "#ef4444",
  png:   "#10b981",
  jpg:   "#10b981",
  jpeg:  "#10b981",
  webp:  "#10b981",
  bmp:   "#10b981",
  gif:   "#f59e0b",
  tiff:  "#10b981",
  docx:  "#3b82f6",
  doc:   "#3b82f6",
  pptx:  "#f97316",
  ppt:   "#f97316",
  txt:   "#64748b",
  rtf:   "#64748b",
  odt:   "#3b82f6",
  odp:   "#f97316",
};

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1_048_576) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1_048_576).toFixed(2)} MB`;
}
