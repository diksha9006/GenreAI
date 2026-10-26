import type { HealthResponse, PredictionResponse } from '../types';

/**
 * Shapes copied from backend/app/schemas.py, used ONLY as test inputs.
 * They stand in for a backend response inside tests; the app itself never fabricates results.
 */
export const musicResult: PredictionResponse = {
  filename: 'song.wav',
  media_type: 'audio',
  modality: 'audio',
  predicted_genre: 'Jazz',
  confidence: 0.8734,
  top_predictions: [
    { genre: 'Jazz', probability: 0.8734 },
    { genre: 'Blues', probability: 0.0801 },
    { genre: 'Classical', probability: 0.0312 },
  ],
  probabilities: [
    { genre: 'Jazz', probability: 0.8734 },
    { genre: 'Blues', probability: 0.0801 },
    { genre: 'Classical', probability: 0.0312 },
    { genre: 'Rock', probability: 0.0153 },
  ],
  model_name: 'GenreAI Mel-CNN (music)',
  processing_ms: 1530,
  details: { total_duration_seconds: 185.2, analyzed_seconds: 30, windows_analyzed: 19, window_seconds: 3 },
  confidence_note: 'Confidence is the model’s own normalised score, not the probability that the prediction is correct.',
};

export const videoResult: PredictionResponse = {
  filename: 'clip.mp4',
  media_type: 'video',
  modality: 'video_frames',
  predicted_genre: 'Archery',
  confidence: 0.64,
  top_predictions: [
    { genre: 'Archery', probability: 0.64 },
    { genre: 'Bowling', probability: 0.3 },
    { genre: 'Golf', probability: 0.06 },
  ],
  probabilities: [
    { genre: 'Archery', probability: 0.64 },
    { genre: 'Bowling', probability: 0.3 },
    { genre: 'Golf', probability: 0.06 },
  ],
  model_name: 'GenreAI MobileNetV2 frame classifier (video)',
  processing_ms: 4200,
  details: {
    video_duration_seconds: 12.5,
    frames_analyzed: 16,
    audio_track_present: true,
    audio_track_analyzed: false,
    analysis_note: 'This model classifies a handful of individual frames and averages the result.',
  },
  confidence_note: 'Confidence is the model’s own normalised score.',
};

export function healthFixture(opts: { musicReady: boolean; videoReady?: boolean }): HealthResponse {
  const status = (key: 'music' | 'video', ready: boolean) => ({
    key,
    name: key === 'music' ? 'GenreAI Mel-CNN (music)' : 'GenreAI MobileNetV2 frame classifier (video)',
    media_type: key === 'music' ? ('audio' as const) : ('video' as const),
    ready,
    status: ready ? ('ready' as const) : ('not_trained' as const),
    message: ready ? 'Trained model artifacts found.' : 'No trained model found. Run the training script.',
    genres: ready ? (key === 'music' ? ['Blues', 'Jazz'] : ['Archery', 'Bowling']) : [],
    missing_artifacts: ready ? [] : ['model.keras'],
  });
  return {
    status: 'ok',
    version: '1.0.0',
    ffmpeg_available: true,
    tensorflow_available: true,
    max_upload_mb: 100,
    models: [status('music', opts.musicReady), status('video', opts.videoReady ?? false)],
  };
}
