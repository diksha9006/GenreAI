import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError, predict, toApiError } from '../services/api';
import { addHistoryEntry } from '../services/history';
import type { AnalysisKind, PredictionResponse } from '../types';

export type AnalysisPhase = 'idle' | 'loading' | 'success' | 'error';

/**
 * State machine for one analysis page: choose a file -> analyze -> show result or error.
 * All network work is delegated to services/api.ts.
 */
export function useAnalysis(kind: AnalysisKind) {
  const [file, setFile] = useState<File | null>(null);
  const [phase, setPhase] = useState<AnalysisPhase>('idle');
  const [result, setResult] = useState<PredictionResponse | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  // Cancel any in-flight request if the page is left.
  useEffect(() => () => abortRef.current?.abort(), []);

  const selectFile = useCallback((next: File) => {
    setFile(next);
    setPhase('idle');
    setResult(null);
    setError(null);
  }, []);

  const removeFile = useCallback(() => {
    setFile(null);
    setPhase('idle');
    setResult(null);
    setError(null);
  }, []);

  const analyze = useCallback(async () => {
    if (!file || phase === 'loading') return;
    const controller = new AbortController();
    abortRef.current = controller;
    setPhase('loading');
    setError(null);
    try {
      const response = await predict(kind, file, controller.signal);
      setResult(response);
      setPhase('success');
      addHistoryEntry(response); // only real, completed analyses are recorded
    } catch (e) {
      const err = toApiError(e);
      if (err.kind === 'cancelled') {
        setPhase('idle');
        return;
      }
      setError(err);
      setPhase('error');
    }
  }, [file, kind, phase]);

  const cancel = useCallback(() => abortRef.current?.abort(), []);

  /** "Analyze another file": back to the empty upload state. */
  const reset = removeFile;

  return { file, phase, result, error, selectFile, removeFile, analyze, cancel, reset };
}
