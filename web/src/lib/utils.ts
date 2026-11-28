// AEROFILE — Utility helpers
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import { FILE_TYPE_COLORS } from "@/types";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function getFileTypeColor(type: string): string {
  return FILE_TYPE_COLORS[type.toLowerCase()] ?? "#64748b";
}

export function getFileTypeLabel(type: string): string {
  return type.toUpperCase();
}

export function getFileExtension(filename: string): string {
  return filename.split(".").pop()?.toLowerCase() ?? "";
}

export function truncateFilename(name: string, maxLen = 32): string {
  if (name.length <= maxLen) return name;
  const ext = getFileExtension(name);
  const base = name.slice(0, name.length - ext.length - 1);
  const keep = maxLen - ext.length - 4;
  return `${base.slice(0, keep)}...${ext}`;
}

export function formatDuration(ms: number): string {
  if (ms < 1000) return `${ms}ms`;
  return `${(ms / 1000).toFixed(1)}s`;
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1_048_576) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1_073_741_824) return `${(bytes / 1_048_576).toFixed(2)} MB`;
  return `${(bytes / 1_073_741_824).toFixed(2)} GB`;
}

export const SUPPORTED_MIME_TYPES = [
  "application/pdf",
  "image/png",
  "image/jpeg",
  "image/webp",
  "image/bmp",
  "image/gif",
  "image/tiff",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "application/msword",
  "application/vnd.openxmlformats-officedocument.presentationml.presentation",
  "application/vnd.ms-powerpoint",
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  "text/csv",
  "text/plain",
  "text/rtf",
  "application/rtf",
  "text/markdown",
  "application/json",
  "application/xml",
  "text/xml",
  "text/html",
];

export const SUPPORTED_EXTENSIONS = [
  ".pdf", ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tiff", ".tif",
  ".docx", ".doc", ".pptx", ".ppt", ".xlsx", ".csv", ".txt", ".rtf", ".md",
  ".json", ".xml", ".html", ".htm",
];
