/**
 * Session history, kept in sessionStorage (cleared when the browser tab closes).
 * Entries are created ONLY from real backend responses; nothing is ever pre-filled.
 */
import type { HistoryEntry, PredictionResponse } from '../types';

const STORAGE_KEY = 'genreai.history.v1';
const MAX_ENTRIES = 50;

function isEntry(v: unknown): v is HistoryEntry {
  if (typeof v !== 'object' || v === null) return false;
  const e = v as Record<string, unknown>;
  return (
    typeof e.id === 'string' &&
    typeof e.filename === 'string' &&
    (e.mediaType === 'audio' || e.mediaType === 'video') &&
    typeof e.predictedGenre === 'string' &&
    typeof e.confidence === 'number' &&
    typeof e.modelName === 'string' &&
    typeof e.timestamp === 'string'
  );
}

/** Newest first. Returns [] if storage is empty, blocked or corrupted. */
export function loadHistory(): HistoryEntry[] {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.filter(isEntry) : [];
  } catch {
    return [];
  }
}

function newId(): string {
  return typeof crypto !== 'undefined' && 'randomUUID' in crypto
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

/** Save one completed analysis. Storage failures are ignored (history is a convenience). */
export function addHistoryEntry(result: PredictionResponse): HistoryEntry {
  const entry: HistoryEntry = {
    id: newId(),
    filename: result.filename,
    mediaType: result.media_type,
    predictedGenre: result.predicted_genre,
    confidence: result.confidence,
    modelName: result.model_name,
    timestamp: new Date().toISOString(),
  };
  try {
    const next = [entry, ...loadHistory()].slice(0, MAX_ENTRIES);
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(next));
  } catch {
    /* storage unavailable or full */
  }
  return entry;
}

export function clearHistory(): void {
  try {
    sessionStorage.removeItem(STORAGE_KEY);
  } catch {
    /* ignore */
  }
}
