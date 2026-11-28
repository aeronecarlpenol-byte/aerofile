// AEROFILE — API Client
import axios from "axios";
import { BRAND } from "@/lib/brand";
import type {
  UploadResponse, SessionInfo, JobResult,
  MergeRequest, MergeValidationRequest, MergeValidationResult, MergeCapabilities,
  ConvertRequest, ConvertCapabilities, BatchConvertRequest, BatchConvertResponse,
  FormatDetectionResult, ImageMetadataResult,
  SplitRequest, CompressRequest, RotateRequest, DeletePagesRequest,
} from "@/types";

const BASE = process.env.NEXT_PUBLIC_API_URL || "";

const api = axios.create({
  baseURL: BASE,
  timeout: 120_000,
});

// ─── Upload ────────────────────────────────────────────────────────────────────

export async function uploadFiles(
  files: File[],
  sessionId?: string,
  onProgress?: (pct: number) => void,
): Promise<UploadResponse> {
  const form = new FormData();
  files.forEach((f) => form.append("files", f));
  if (sessionId) form.append("session_id", sessionId);

  const { data } = await api.post<UploadResponse>("/api/upload", form, {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 0, // Allow large uploads up to 2 GB without premature timeout
    onUploadProgress: (e) => {
      if (onProgress && e.total) {
        onProgress(Math.round((e.loaded / e.total) * 100));
      }
    },
  });
  return data;
}

export async function getSession(sessionId: string): Promise<SessionInfo> {
  const { data } = await api.get<SessionInfo>(`/api/session/${sessionId}`);
  return data;
}

export async function deleteSession(sessionId: string): Promise<void> {
  await api.delete(`/api/session/${sessionId}`);
}

// ─── Merge ─────────────────────────────────────────────────────────────────────

export async function getMergeCapabilities(): Promise<MergeCapabilities> {
  const { data } = await api.get<MergeCapabilities>("/api/merge/capabilities");
  return data;
}

export async function validateMerge(req: MergeValidationRequest): Promise<MergeValidationResult> {
  const { data } = await api.post<MergeValidationResult>("/api/merge/validate", req);
  return data;
}

export async function mergeFiles(req: MergeRequest): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/merge", req);
  return data;
}

// ─── Convert ───────────────────────────────────────────────────────────────────

export async function getConvertCapabilities(): Promise<ConvertCapabilities> {
  const { data } = await api.get<ConvertCapabilities>("/api/convert/capabilities");
  return data;
}

export async function convertFile(req: ConvertRequest, signal?: AbortSignal): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/convert", req, { signal });
  return data;
}

export async function convertBatch(req: BatchConvertRequest, signal?: AbortSignal): Promise<BatchConvertResponse> {
  const { data } = await api.post<BatchConvertResponse>("/api/convert/batch", req, { signal });
  return data;
}

export async function detectFileFormat(file: File): Promise<FormatDetectionResult> {
  const form = new FormData();
  form.append("file", file.slice(0, 1024), file.name);
  const { data } = await api.post<FormatDetectionResult>("/api/detect", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function transformImageTool(req: {
  session_id: string;
  file_id: string;
  output_format: string;
  quality?: number;
  width?: number;
  height?: number;
  preserve_aspect_ratio?: boolean;
  rotate_angle?: number;
  crop_left?: number;
  crop_top?: number;
  crop_right?: number;
  crop_bottom?: number;
}): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/tools/image/transform", req);
  return data;
}

export async function getImageMetadata(session_id: string, file_id: string): Promise<ImageMetadataResult> {
  const { data } = await api.post<ImageMetadataResult>("/api/tools/image/metadata", { session_id, file_id });
  return data;
}

export async function processDataTool(req: {
  operation: "format_json" | "validate_json" | "format_xml" | "validate_xml";
  content: string;
  indent?: number;
}): Promise<{ valid: boolean; formatted?: string | null; error?: string | null }> {
  const { data } = await api.post("/api/tools/data/process", req);
  return data;
}

// ─── PDF Tools ─────────────────────────────────────────────────────────────────

export async function rotatePDF(req: RotateRequest): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/pdf/rotate", req);
  return data;
}

export async function deletePDFPages(req: DeletePagesRequest): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/pdf/delete-pages", req);
  return data;
}

export async function extractPDFPages(req: { session_id: string; file_id: string; pages: number[] }): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/pdf/extract", req);
  return data;
}

export async function reorderPDFPages(req: { session_id: string; file_id: string; page_order: number[] }): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/pdf/reorder", req);
  return data;
}

export async function duplicatePDFPages(req: { session_id: string; file_id: string; pages: number[] }): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/pdf/duplicate", req);
  return data;
}

export async function splitPDF(req: SplitRequest): Promise<{ job_id: string; parts: any[]; zip_download_url?: string }> {
  const { data } = await api.post("/api/pdf/split", req);
  return data;
}

export async function compressPDF(req: CompressRequest & { preset?: string }): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/pdf/compress", req);
  return data;
}

export async function addPDFPageNumbers(req: { session_id: string; file_id: string; position: string; start_number: number }): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/pdf/page-numbers", req);
  return data;
}

export async function addPDFWatermark(req: { session_id: string; file_id: string; text: string; opacity: number }): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/pdf/watermark", req);
  return data;
}

export async function addPDFBlankPages(req: { session_id: string; file_id: string; insert_at: number[]; count: number }): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/pdf/blank-pages", req);
  return data;
}

export async function protectPDF(req: { session_id: string; file_id: string; password: string; allow_printing: boolean; allow_copying: boolean }): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/pdf/protect", req);
  return data;
}

export async function unlockPDF(req: { session_id: string; file_id: string; password: string }): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/pdf/unlock", req);
  return data;
}

export async function getPDFMetadata(sessionId: string, fileId: string): Promise<{ encrypted: boolean; page_count: number | null; metadata: Record<string, string> }> {
  const { data } = await api.get(`/api/pdf/metadata/${sessionId}/${fileId}`);
  return data;
}

export async function updatePDFMetadata(req: { session_id: string; file_id: string; title?: string; author?: string; subject?: string; keywords?: string }): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/pdf/metadata", req);
  return data;
}

// ─── Preview ───────────────────────────────────────────────────────────────────

export function getPreviewUrl(sessionId: string, fileId: string, pageIndex: number): string {
  return `${BASE}/api/preview/${sessionId}/${fileId}/${pageIndex}`;
}

// ─── Download ──────────────────────────────────────────────────────────────────

export function getDownloadUrl(jobId: string, filename?: string): string {
  return filename
    ? `${BASE}/api/download/${jobId}/${filename}`
    : `${BASE}/api/download/${jobId}`;
}

export async function triggerDownload(jobId: string, filename?: string): Promise<void> {
  const url = getDownloadUrl(jobId, filename);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename || BRAND.defaultDownloadName;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
}
