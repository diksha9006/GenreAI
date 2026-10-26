/**
 * Types mirror the backend contract in backend/app/schemas.py and backend/app/errors.py.
 * Field names are snake_case on purpose: they are exactly what the API returns.
 */

/** Which analyzer the user is using. Matches the backend's `key` and URL prefix. */
export type AnalysisKind = 'music' | 'video';

/** The kind of media a file contains. Matches `media_type` in the backend. */
export type MediaType = 'audio' | 'video';

export interface ClassScore {
  genre: string;
  /** Model probability between 0 and 1 (NOT a percentage). Convert only for display. */
  probability: number;
}

/** Response of POST /api/music/predict and POST /api/video/predict. */
export interface PredictionResponse {
  filename: string;
  media_type: MediaType;
  /** What the model actually looked at: audio, or sampled video frames only. */
  modality: 'audio' | 'video_frames';
  predicted_genre: string;
  /** Between 0 and 1 (NOT a percentage). */
  confidence: number;
  top_predictions: ClassScore[];
  /** Every class, sorted by probability (highest first). */
  probabilities: ClassScore[];
  model_name: string;
  processing_ms: number;
  /** Extra, endpoint-specific facts (durations, frames analysed, notes). Read defensively. */
  details: Record<string, unknown>;
  confidence_note: string;
}

export type ModelState = 'ready' | 'not_trained' | 'tensorflow_missing' | 'invalid_artifacts';

export interface ModelStatus {
  key: AnalysisKind;
  name: string;
  media_type: MediaType;
  ready: boolean;
  status: ModelState;
  message: string;
  genres: string[];
  missing_artifacts: string[];
}

/** Response of GET /api/health. */
export interface HealthResponse {
  status: 'ok';
  version: string;
  ffmpeg_available: boolean;
  tensorflow_available: boolean;
  max_upload_mb: number;
  models: ModelStatus[];
}

/** Response of GET /api/music/genres and GET /api/video/genres. */
export interface GenresResponse {
  ready: boolean;
  genres: string[];
  message?: string | null;
}

/** Error body used by every backend error: { "error": { code, message, hint } }. */
export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    hint?: string | null;
  };
}

/** How the frontend groups failures so the UI can explain them well. */
export type ApiErrorKind =
  | 'network' // backend unreachable / blocked by CORS
  | 'timeout'
  | 'cancelled'
  | 'model_not_ready' // 503 model_not_ready, or 500 model_load_failed
  | 'file_too_large' // 413
  | 'unsupported_file' // 415
  | 'empty_file' // 400
  | 'invalid_media' // 422 invalid_media / processing_limit_exceeded
  | 'invalid_request' // 422 invalid_request, other 400s
  | 'server' // 5xx and 503 such as ffmpeg_unavailable
  | 'unexpected'; // 2xx with a body we do not recognise

/** One finished analysis, stored for the session history page. Built only from real responses. */
export interface HistoryEntry {
  id: string;
  filename: string;
  mediaType: MediaType;
  predictedGenre: string;
  /** Between 0 and 1, exactly as returned by the backend. */
  confidence: number;
  modelName: string;
  /** ISO 8601 timestamp of when the response arrived. */
  timestamp: string;
}
