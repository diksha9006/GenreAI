import { useEffect, useRef, useState, type DragEvent, type KeyboardEvent } from 'react';
import { FileAudio, FileVideo, RefreshCw, Trash2, UploadCloud } from 'lucide-react';
import type { MediaType } from '../types';
import { formatBytes } from '../utils/format';
import { ACCEPTED_EXTENSIONS, DEFAULT_MAX_UPLOAD_MB, formatList, validateFile } from '../utils/validation';
import { ErrorMessage } from './ErrorMessage';

interface UploadZoneProps {
  kind: MediaType;
  /** The currently selected (already validated) file, if any. */
  file: File | null;
  /** Called only with files that passed validation. */
  onSelect: (file: File) => void;
  onRemove: () => void;
  maxMb?: number;
  disabled?: boolean;
}

/**
 * Drag-and-drop + file picker. Validates the file before accepting it, then shows
 * name, size and a native audio/video preview with Replace and Remove controls.
 */
export function UploadZone({ kind, file, onSelect, onRemove, maxMb = DEFAULT_MAX_UPLOAD_MB, disabled = false }: UploadZoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [problem, setProblem] = useState<{ message: string; hint?: string } | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);

  // Create (and always release) a temporary URL so the browser can preview the file locally.
  useEffect(() => {
    if (!file || typeof URL.createObjectURL !== 'function') {
      setPreviewUrl(null);
      return;
    }
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  const noun = kind === 'audio' ? 'audio' : 'video';
  const Icon = kind === 'audio' ? FileAudio : FileVideo;

  function openPicker() {
    if (!disabled) inputRef.current?.click();
  }

  function handleFiles(list: FileList | null) {
    const picked = list?.[0];
    if (!picked) return;
    const result = validateFile(picked, kind, maxMb);
    if (!result.valid) {
      setProblem({ message: result.message ?? 'This file cannot be used.', hint: result.hint });
      return;
    }
    setProblem(null);
    onSelect(picked);
  }

  function onDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragging(false);
    if (disabled) return;
    handleFiles(e.dataTransfer.files);
  }

  function onKeyDown(e: KeyboardEvent<HTMLDivElement>) {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      openPicker();
    }
  }

  return (
    <div className="space-y-4">
      {/* The real <input>; the styled area below forwards clicks and key presses to it. */}
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED_EXTENSIONS[kind].join(',')}
        className="sr-only"
        tabIndex={-1}
        aria-label={`Choose ${noun} file`}
        disabled={disabled}
        onChange={(e) => {
          handleFiles(e.target.files);
          e.target.value = ''; // allow picking the same file again after removing it
        }}
      />

      {file ? (
        <div className="card space-y-4 p-4 sm:p-5">
          <div className="flex flex-wrap items-center gap-3">
            <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
              <Icon className="h-5 w-5" aria-hidden="true" />
            </span>
            <div className="min-w-0 flex-1">
              <p className="truncate font-semibold text-slate-900" title={file.name}>
                {file.name}
              </p>
              <p className="text-sm text-slate-600">{formatBytes(file.size)}</p>
            </div>
            <div className="flex gap-2">
              <button type="button" className="btn-secondary px-3 py-1.5 text-xs" onClick={openPicker} disabled={disabled}>
                <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                Replace
              </button>
              <button type="button" className="btn-danger px-3 py-1.5 text-xs" onClick={onRemove} disabled={disabled}>
                <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                Remove
              </button>
            </div>
          </div>

          {previewUrl &&
            (kind === 'audio' ? (
              <audio controls src={previewUrl} className="w-full" aria-label={`Preview of ${file.name}`} />
            ) : (
              <video controls src={previewUrl} className="max-h-80 w-full rounded-xl bg-slate-900" aria-label={`Preview of ${file.name}`} />
            ))}
        </div>
      ) : (
        <div
          role="button"
          tabIndex={disabled ? -1 : 0}
          aria-disabled={disabled}
          aria-label={`Upload ${noun} file. Drag and drop a file here, or press Enter to browse.`}
          onClick={openPicker}
          onKeyDown={onKeyDown}
          onDragOver={(e) => {
            e.preventDefault();
            if (!disabled) setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={`flex cursor-pointer flex-col items-center gap-3 rounded-2xl border-2 border-dashed px-6 py-12 text-center transition ${
            dragging ? 'border-indigo-500 bg-indigo-50' : 'border-slate-300 bg-white hover:border-indigo-400 hover:bg-slate-50'
          } ${disabled ? 'cursor-not-allowed opacity-60' : ''}`}
        >
          <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-100 to-violet-100 text-indigo-600">
            <UploadCloud className="h-7 w-7" aria-hidden="true" />
          </span>
          <p className="text-base font-semibold text-slate-900">Drag and drop your {noun} file here</p>
          <p className="text-sm text-slate-600">
            or <span className="font-semibold text-indigo-700 underline underline-offset-2">browse files</span>
          </p>
          <p className="text-xs text-slate-500">
            Supported formats: {formatList(kind)} · up to {maxMb} MB
          </p>
        </div>
      )}

      {problem && <ErrorMessage title="This file can't be used" message={problem.message} hint={problem.hint} />}
    </div>
  );
}
