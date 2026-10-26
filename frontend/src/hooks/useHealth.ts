import { useCallback, useEffect, useState } from 'react';
import { getHealth, toApiError, type ApiError } from '../services/api';
import type { AnalysisKind, HealthResponse, ModelStatus } from '../types';

export interface HealthState {
  health: HealthResponse | null;
  loading: boolean;
  error: ApiError | null;
  refresh: () => void;
}

/** Loads GET /api/health once, and again whenever `refresh()` is called. */
export function useHealth(): HealthState {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<ApiError | null>(null);
  const [tick, setTick] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    getHealth(controller.signal)
      .then((h) => {
        setHealth(h);
        setError(null);
      })
      .catch((e: unknown) => {
        const err = toApiError(e);
        if (err.kind === 'cancelled') return; // component unmounted or re-fetching
        setHealth(null);
        setError(err);
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [tick]);

  const refresh = useCallback(() => setTick((t) => t + 1), []);
  return { health, loading, error, refresh };
}

export function modelFor(health: HealthResponse | null, kind: AnalysisKind): ModelStatus | undefined {
  return health?.models.find((m) => m.key === kind);
}
