// AEROFILE — API Client
import axios from "axios";
import { BRAND } from "@/lib/brand";
import type {
  UploadResponse, SessionInfo, JobResult,
  MergeRequest, MergeValidationRequest, MergeValidationResult, MergeCapabilities,
  ConvertRequest, SplitRequest, CompressRequest, RotateRequest, DeletePagesRequest,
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

export async function convertFile(req: ConvertRequest): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/convert", req);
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

export async function splitPDF(req: SplitRequest): Promise<{ job_id: string; parts: any[] }> {
  const { data } = await api.post("/api/pdf/split", req);
  return data;
}

export async function compressPDF(req: CompressRequest): Promise<JobResult> {
  const { data } = await api.post<JobResult>("/api/pdf/compress", req);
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
