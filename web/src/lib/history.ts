// AEROFILE — Local Conversion History (Privacy-First: metadata only in localStorage, never file contents)
import type { ConversionHistoryEntry } from "@/types";

const STORAGE_KEY = "aerofile_conversion_history_v1";
const MAX_ENTRIES = 50;

export function getConversionHistory(): ConversionHistoryEntry[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function addConversionHistory(entry: Omit<ConversionHistoryEntry, "id" | "timestamp">): ConversionHistoryEntry[] {
  if (typeof window === "undefined") return [];
  const next: ConversionHistoryEntry = {
    ...entry,
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    timestamp: new Date().toISOString(),
  };
  const current = getConversionHistory();
  const updated = [next, ...current].slice(0, MAX_ENTRIES);
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
  } catch {
    // ignore storage quota errors
  }
  return updated;
}

export function removeConversionHistoryItem(id: string): ConversionHistoryEntry[] {
  if (typeof window === "undefined") return [];
  const updated = getConversionHistory().filter((item) => item.id !== id);
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
  } catch {
    // ignore
  }
  return updated;
}

export function clearConversionHistory(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // ignore
  }
}
