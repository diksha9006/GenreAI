import type { AnalysisKind, ApiErrorKind } from '../types';

/** Shown whenever the backend reports that no usable trained model exists. */
export const MISSING_MODEL_MESSAGE: Record<AnalysisKind, string> = {
  music:
    'The music classification model has not been trained or configured yet. Please follow the model-training instructions.',
  video:
    'The video classification model has not been trained or configured yet. Please follow the model-training instructions.',
};

/** Short headline for each kind of error. */
export function errorTitle(kind: ApiErrorKind): string {
  switch (kind) {
    case 'network':
      return 'Cannot reach the backend';
    case 'timeout':
      return 'The analysis took too long';
    case 'cancelled':
      return 'Analysis cancelled';
    case 'model_not_ready':
      return 'Model not available';
    case 'file_too_large':
      return 'File too large';
    case 'unsupported_file':
      return 'Unsupported file type';
    case 'empty_file':
      return 'Empty file';
    case 'invalid_media':
      return 'The file could not be analyzed';
    case 'invalid_request':
      return 'Request rejected';
    case 'server':
      return 'Server problem';
    case 'unexpected':
      return 'Unexpected response';
  }
}
