// AEROFILE — TypeScript type definitions

export type FileType =
  | "pdf" | "png" | "jpg" | "jpeg" | "webp"
  | "bmp" | "gif" | "tiff" | "ico" | "avif"
  | "docx" | "doc" | "pptx" | "ppt" | "xlsx" | "csv" | "tsv"
  | "txt" | "md" | "rtf" | "json" | "xml" | "html" | "svg"
  | "odt" | "odp" | "ods" | "zip" | "tar" | "gz"
  | "mp3" | "wav" | "flac" | "aac" | "ogg" | "m4a" | "opus"
  | "mp4" | "mov" | "mkv" | "webm" | "avi";

export type OutputFormat =
  | "pdf" | "docx" | "txt" | "md" | "html" | "json" | "xml" | "rtf"
  | "csv" | "tsv" | "xlsx" | "ods" | "odt" | "pptx"
  | "png" | "jpg" | "webp" | "bmp" | "tiff" | "gif" | "ico" | "avif"
  | "zip" | "tar" | "gz"
  | "mp3" | "wav" | "flac" | "aac" | "ogg" | "m4a" | "opus"
  | "mp4" | "mov" | "mkv" | "webm" | "avi";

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
  is_lossy?: boolean;
  warnings: string[];
}

export interface PageOperation {
  file_id: string;
  page_index: number; // 0-based
  rotation?: number;  // 0, 90, 180, 270
}

export interface MergeConfigOptions {
  preserve_bookmarks?: boolean;
  preserve_metadata?: boolean;
  image_quality?: number;
  image_orientation?: "auto" | "portrait" | "landscape";
  image_sizing?: "original" | "fit_a4" | "match_first";
  add_section_breaks?: boolean;
  preserve_styles?: boolean;
  csv_delimiter?: string;
  worksheet_mode?: "separate" | "append";
  preserve_layouts?: boolean;
  audio_bitrate?: string;
  audio_sample_rate?: number;
  audio_channels?: number;
  video_resolution?: string;
  video_codec?: string;
  video_quality?: number;
}

export interface MergeRequest {
  session_id: string;
  file_order: string[];
  page_operations: PageOperation[];
  output_format: OutputFormat;
  deleted_pages: PageOperation[];
  options?: MergeConfigOptions;
}

export interface MergeValidationRequest {
  session_id: string;
  file_order: string[];
  output_format?: OutputFormat;
  options?: MergeConfigOptions;
}

export interface MergeGroup {
  group_id: string;
  category: string;
  handler_name: string;
  recommended_output_format: OutputFormat;
  supported_output_formats: OutputFormat[];
  file_ids: string[];
  filenames: string[];
}

export interface MergeValidationResult {
  valid: boolean;
  errors: string[];
  warnings: string[];
  duplicates: string[];
  handler_name?: string;
  recommended_output_format?: OutputFormat;
  supported_output_formats: OutputFormat[];
  groups: MergeGroup[];
}

export interface MergeCapabilities {
  enabled_formats: string[];
  handlers: {
    handler: string;
    category: string;
    input_formats: string[];
    output_formats: OutputFormat[];
  }[];
  unavailable_handlers: {
    handler: string;
    category: string;
    reason: string;
  }[];
}

export interface ConvertCapabilities {
  matrix: Record<string, OutputFormat[]>;
  supported_sources: string[];
  lossy_targets?: string[];
  optional_backends: Record<string, boolean>;
}

export interface FormatDetectionResult {
  filename: string;
  declared_extension: string | null;
  detected_format: string | null;
  signature_format: string | null;
  mismatched_extension: boolean;
  category: string;
  mime_type: string;
  recommended_outputs: OutputFormat[];
  is_supported: boolean;
  warnings: string[];
}

export interface ImageMetadataResult {
  format: string;
  width: number;
  height: number;
  mode: string;
  has_transparency: boolean;
  dpi?: number[] | null;
  exif: Record<string, string>;
}

export interface ConversionHistoryEntry {
  id: string;
  originalFilename: string;
  outputFilename: string;
  conversionType: string;
  timestamp: string;
  status: "completed" | "failed";
  processingMode: "local" | "server";
  sizeBytes?: number;
}

export interface BatchConvertItem {
  file_id: string;
  output_format: OutputFormat;
  quality?: number;
  width?: number;
  height?: number;
  preserve_aspect_ratio?: boolean;
  preserve_transparency?: boolean;
  preserve_metadata?: boolean;
}

export interface BatchConvertRequest {
  session_id: string;
  items: BatchConvertItem[];
}

export interface BatchConvertResponse {
  job_id: string;
  zip_download_url?: string | null;
  completed_count: number;
  failed_count: number;
  results: {
    file_id: string;
    original_name: string;
    status: "completed" | "failed";
    output_filename?: string;
    output_format?: string;
    size_bytes?: number;
    duration_ms?: number;
    download_url?: string;
    error?: string;
  }[];
}

export interface ConvertRequest {
  session_id: string;
  file_id: string;
  output_format: OutputFormat;
  quality?: number;
  width?: number;
  height?: number;
  preserve_aspect_ratio?: boolean;
  preserve_transparency?: boolean;
  preserve_metadata?: boolean;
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
