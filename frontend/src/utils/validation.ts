import type { MediaType } from '../types';

/**
 * These lists match backend/app/utils/files.py (AUDIO_EXTENSIONS / VIDEO_EXTENSIONS).
 * The backend still re-checks everything (including the file's real signature), so this
 * client-side check only exists to give instant feedback before a big upload.
 */
export const ACCEPTED_EXTENSIONS: Record<MediaType, readonly string[]> = {
  audio: ['.wav', '.mp3', '.flac'],
  video: ['.mp4', '.mov', '.avi', '.webm'],
};

/** Backend default (MAX_UPLOAD_MB). The live value from /api/health replaces this when known. */
export const DEFAULT_MAX_UPLOAD_MB = 100;

export interface ValidationResult {
  valid: boolean;
  message?: string;
  hint?: string;
}

export function getExtension(filename: string): string {
  const base = filename.replace(/\\/g, '/').split('/').pop() ?? '';
  const dot = base.lastIndexOf('.');
  return dot > 0 ? base.slice(dot).toLowerCase() : '';
}

export function formatList(kind: MediaType): string {
  return ACCEPTED_EXTENSIONS[kind].map((e) => e.slice(1).toUpperCase()).join(', ');
}

export function validateFile(
  file: File,
  kind: MediaType,
  maxMb: number = DEFAULT_MAX_UPLOAD_MB,
): ValidationResult {
  if (file.size === 0) {
    return { valid: false, message: 'This file is empty.', hint: 'Choose a file that contains data.' };
  }

  const ext = getExtension(file.name);
  const allowed = ACCEPTED_EXTENSIONS[kind];
  if (!allowed.includes(ext)) {
    const other: MediaType = kind === 'audio' ? 'video' : 'audio';
    const looksLikeOther = ACCEPTED_EXTENSIONS[other].includes(ext);
    return {
      valid: false,
      message: `Unsupported file type "${ext || 'none'}".`,
      hint:
        `Accepted ${kind} formats: ${formatList(kind)}.` +
        (looksLikeOther ? ` This looks like ${other} — use the ${other === 'audio' ? 'music' : 'video'} analyzer instead.` : ''),
    };
  }

  // Mirror the backend: it rejects MIME types other than audio/*, video/* or octet-stream.
  const type = file.type.toLowerCase();
  if (type && !(type.startsWith('audio/') || type.startsWith('video/') || type === 'application/octet-stream')) {
    return {
      valid: false,
      message: `Unexpected content type "${file.type}".`,
      hint: `Accepted ${kind} formats: ${formatList(kind)}.`,
    };
  }

  if (file.size > maxMb * 1024 * 1024) {
    return {
      valid: false,
      message: `This file is larger than the ${maxMb} MB upload limit.`,
      hint: 'Use a smaller or shorter file.',
    };
  }

  return { valid: true };
}
