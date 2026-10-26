/**
 * Central API service. This is the ONLY file that talks to the backend.
 *
 * Routes, request fields and response shapes below were taken from the real backend source
 * (backend/app/routes/*.py, schemas.py, errors.py, main.py):
 *
 *   GET  /api/health            -> HealthResponse
 *   GET  /api/music/genres      -> GenresResponse
 *   POST /api/music/predict     -> PredictionResponse   (multipart form field "file")
 *   GET  /api/video/genres      -> GenresResponse
 *   POST /api/video/predict     -> PredictionResponse   (multipart form field "file")
 *
 * Every backend error has the shape { "error": { "code", "message", "hint" } }.
 */
import type {
  AnalysisKind,
  ApiErrorKind,
  ClassScore,
  GenresResponse,
  HealthResponse,
  ModelStatus,
  PredictionResponse,
} from '../types';
import { MISSING_MODEL_MESSAGE } from '../utils/messages';

export const API_BASE_URL: string = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(
  /\/+$/,
  '',
);

export const ROUTES = {
  health: '/api/health',
  genres: { music: '/api/music/genres', video: '/api/video/genres' },
  predict: { music: '/api/music/predict', video: '/api/video/predict' },
} as const;

const SHORT_TIMEOUT_MS = 10_000;
// Decoding + inference on a long video can legitimately take a while.
const PREDICT_TIMEOUT_MS = 5 * 60_000;

/* ------------------------------------------------------------------ errors */

export class ApiError extends Error {
  readonly kind: ApiErrorKind;
  readonly status?: number;
  /** Stable backend error code such as "model_not_ready" or "file_too_large". */
  readonly code?: string;
  /** Extra advice from the backend (e.g. the training command). */
  readonly hint?: string;
  /** The backend's own message, when we show a friendlier headline instead. */
  readonly detail?: string;

  constructor(
    kind: ApiErrorKind,
    message: string,
    extra: { status?: number; code?: string; hint?: string; detail?: string } = {},
  ) {
    super(message);
    this.name = 'ApiError';
    this.kind = kind;
    this.status = extra.status;
    this.code = extra.code;
    this.hint = extra.hint;
    this.detail = extra.detail;
  }
}

/** Turn anything thrown into an ApiError so the UI only has one thing to handle. */
export function toApiError(err: unknown): ApiError {
  if (err instanceof ApiError) return err;
  return new ApiError('unexpected', err instanceof Error ? err.message : 'Something unexpected went wrong.');
}

const CODE_TO_KIND: Record<string, ApiErrorKind> = {
  model_not_ready: 'model_not_ready',
  model_load_failed: 'model_not_ready',
  file_too_large: 'file_too_large',
  unsupported_file_type: 'unsupported_file',
  empty_file: 'empty_file',
  invalid_media: 'invalid_media',
  processing_limit_exceeded: 'invalid_media',
  invalid_request: 'invalid_request',
  ffmpeg_unavailable: 'server',
  internal_error: 'server',
};

function kindFor(status: number, code?: string): ApiErrorKind {
  if (code && CODE_TO_KIND[code]) return CODE_TO_KIND[code];
  // No (known) code, e.g. a proxy or framework error: fall back to the HTTP status.
  if (status === 400) return 'invalid_request';
  if (status === 413) return 'file_too_large';
  if (status === 415) return 'unsupported_file';
  if (status === 422) return 'invalid_media';
  return 'server';
}

function fallbackMessage(status: number): string {
  switch (status) {
    case 400:
      return 'The server rejected the request. The file may be empty or damaged.';
    case 413:
      return 'The file is too large for the server.';
    case 415:
      return 'That file type is not supported.';
    case 422:
      return 'The server could not process this file. It may be corrupt or in an unsupported format.';
    case 503:
      return 'The service is temporarily unavailable. The model or a required tool (such as FFmpeg) may not be ready.';
    default:
      return status >= 500 ? 'The server hit an unexpected error.' : `The request failed (HTTP ${status}).`;
  }
}

const isRecord = (v: unknown): v is Record<string, unknown> =>
  typeof v === 'object' && v !== null && !Array.isArray(v);

function errorFromResponse(status: number, payload: unknown, analysis?: AnalysisKind): ApiError {
  const body = isRecord(payload) && isRecord(payload.error) ? payload.error : undefined;
  const code = typeof body?.code === 'string' ? body.code : undefined;
  const backendMessage = typeof body?.message === 'string' ? body.message : undefined;
  const hint = typeof body?.hint === 'string' && body.hint ? body.hint : undefined;
  const kind = kindFor(status, code);

  if (kind === 'model_not_ready') {
    // Never fall back to a local guess: surface the missing-model state clearly.
    const friendly = analysis
      ? MISSING_MODEL_MESSAGE[analysis]
      : 'The classification model has not been trained or configured yet. Please follow the model-training instructions.';
    return new ApiError(kind, friendly, { status, code, hint, detail: backendMessage });
  }
  return new ApiError(kind, backendMessage ?? fallbackMessage(status), { status, code, hint });
}

/* ------------------------------------------------------- response checking */

const isNum = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);

const isClassScore = (v: unknown): v is ClassScore =>
  isRecord(v) && typeof v.genre === 'string' && isNum(v.probability);

export function isPredictionResponse(v: unknown): v is PredictionResponse {
  return (
    isRecord(v) &&
    typeof v.filename === 'string' &&
    (v.media_type === 'audio' || v.media_type === 'video') &&
    (v.modality === 'audio' || v.modality === 'video_frames') &&
    typeof v.predicted_genre === 'string' &&
    isNum(v.confidence) &&
    Array.isArray(v.top_predictions) &&
    v.top_predictions.every(isClassScore) &&
    Array.isArray(v.probabilities) &&
    v.probabilities.length > 0 &&
    v.probabilities.every(isClassScore) &&
    typeof v.model_name === 'string' &&
    isNum(v.processing_ms) &&
    isRecord(v.details) &&
    typeof v.confidence_note === 'string'
  );
}

const isModelStatus = (v: unknown): v is ModelStatus =>
  isRecord(v) &&
  (v.key === 'music' || v.key === 'video') &&
  typeof v.name === 'string' &&
  typeof v.ready === 'boolean' &&
  typeof v.status === 'string' &&
  typeof v.message === 'string' &&
  Array.isArray(v.genres) &&
  v.genres.every((g) => typeof g === 'string') &&
  Array.isArray(v.missing_artifacts);

export function isHealthResponse(v: unknown): v is HealthResponse {
  return (
    isRecord(v) &&
    v.status === 'ok' &&
    typeof v.version === 'string' &&
    typeof v.ffmpeg_available === 'boolean' &&
    typeof v.tensorflow_available === 'boolean' &&
    isNum(v.max_upload_mb) &&
    Array.isArray(v.models) &&
    v.models.every(isModelStatus)
  );
}

export function isGenresResponse(v: unknown): v is GenresResponse {
  return (
    isRecord(v) && typeof v.ready === 'boolean' && Array.isArray(v.genres) && v.genres.every((g) => typeof g === 'string')
  );
}

/* ----------------------------------------------------------------- request */

interface RequestOptions {
  method?: 'GET' | 'POST';
  body?: FormData;
  signal?: AbortSignal;
  timeoutMs: number;
  analysis?: AnalysisKind;
}

async function request<T>(path: string, guard: (v: unknown) => v is T, opts: RequestOptions): Promise<T> {
  const controller = new AbortController();
  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, opts.timeoutMs);
  const forwardAbort = () => controller.abort();
  if (opts.signal) {
    if (opts.signal.aborted) controller.abort();
    else opts.signal.addEventListener('abort', forwardAbort, { once: true });
  }

  /** Explain why fetch() / body reading failed. */
  const failure = (): ApiError => {
    if (timedOut) {
      return new ApiError('timeout', 'The backend did not answer in time. Try a shorter file, or check that the backend is still running.');
    }
    if (opts.signal?.aborted) return new ApiError('cancelled', 'The analysis was cancelled.');
    return new ApiError(
      'network',
      `Could not reach the GenreAI backend at ${API_BASE_URL}. Make sure it is running, that VITE_API_BASE_URL is correct, and that this site's address is allowed by the backend's CORS_ORIGINS setting.`,
    );
  };

  try {
    let response: Response;
    try {
      response = await fetch(`${API_BASE_URL}${path}`, {
        method: opts.method ?? 'GET',
        body: opts.body, // FormData: the browser sets the multipart boundary itself
        signal: controller.signal,
        headers: { Accept: 'application/json' },
      });
    } catch {
      throw failure();
    }

    let text: string;
    try {
      text = await response.text();
    } catch {
      throw failure();
    }

    let payload: unknown;
    try {
      payload = text ? JSON.parse(text) : undefined;
    } catch {
      payload = undefined; // not JSON (e.g. an HTML error page)
    }

    if (!response.ok) throw errorFromResponse(response.status, payload, opts.analysis);

    if (!guard(payload)) {
      throw new ApiError(
        'unexpected',
        `The server at ${API_BASE_URL} returned a response this app does not understand. Check that VITE_API_BASE_URL points at the GenreAI backend and that its version matches this frontend.`,
        { status: response.status },
      );
    }
    return payload;
  } finally {
    clearTimeout(timer);
    opts.signal?.removeEventListener('abort', forwardAbort);
  }
}

/* -------------------------------------------------------------- public API */

export function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  return request(ROUTES.health, isHealthResponse, { timeoutMs: SHORT_TIMEOUT_MS, signal });
}

export function getGenres(kind: AnalysisKind, signal?: AbortSignal): Promise<GenresResponse> {
  return request(ROUTES.genres[kind], isGenresResponse, { timeoutMs: SHORT_TIMEOUT_MS, signal, analysis: kind });
}

/** Upload one file (multipart field "file") and return the backend's real prediction. */
export function predict(kind: AnalysisKind, file: File, signal?: AbortSignal): Promise<PredictionResponse> {
  const form = new FormData();
  form.append('file', file, file.name);
  return request(ROUTES.predict[kind], isPredictionResponse, {
    method: 'POST',
    body: form,
    signal,
    timeoutMs: PREDICT_TIMEOUT_MS,
    analysis: kind,
  });
}

export const predictMusic = (file: File, signal?: AbortSignal) => predict('music', file, signal);
export const predictVideo = (file: File, signal?: AbortSignal) => predict('video', file, signal);
