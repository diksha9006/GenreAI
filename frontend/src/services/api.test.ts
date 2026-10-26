import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError, getHealth, predict } from './api';
import { healthFixture, musicResult } from '../test/fixtures';

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
}

function errorBody(code: string, message: string, hint: string | null = null) {
  return { error: { code, message, hint } };
}

const audio = new File([new Uint8Array(8)], 'song.wav', { type: 'audio/wav' });

async function failureOf(promise: Promise<unknown>): Promise<ApiError> {
  try {
    await promise;
  } catch (e) {
    expect(e).toBeInstanceOf(ApiError);
    return e as ApiError;
  }
  throw new Error('Expected the request to fail');
}

describe('api service', () => {
  const fetchMock = vi.fn();

  beforeEach(() => {
    fetchMock.mockReset();
    vi.stubGlobal('fetch', fetchMock);
  });
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('POSTs the file as multipart field "file" to the real music route', async () => {
    fetchMock.mockResolvedValue(jsonResponse(musicResult));
    const result = await predict('music', audio);

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toMatch(/\/api\/music\/predict$/);
    expect(init.method).toBe('POST');
    expect(init.body).toBeInstanceOf(FormData);
    expect((init.body as FormData).get('file')).toBeInstanceOf(File);
    // The browser must set the multipart boundary itself.
    expect(JSON.stringify(init.headers)).not.toMatch(/content-type/i);
    expect(result.predicted_genre).toBe('Jazz');
    expect(result.confidence).toBe(0.8734); // untouched fraction, not converted
  });

  it('uses the video route for video', async () => {
    fetchMock.mockResolvedValue(jsonResponse({ ...musicResult, media_type: 'video', modality: 'video_frames' }));
    await predict('video', new File([new Uint8Array(8)], 'clip.mp4'));
    expect((fetchMock.mock.calls[0] as [string])[0]).toMatch(/\/api\/video\/predict$/);
  });

  it('reads GET /api/health', async () => {
    fetchMock.mockResolvedValue(jsonResponse(healthFixture({ musicReady: true })));
    const health = await getHealth();
    expect(health.models[0].ready).toBe(true);
    expect((fetchMock.mock.calls[0] as [string])[0]).toMatch(/\/api\/health$/);
  });

  it('reports a network failure with a clear message', async () => {
    fetchMock.mockRejectedValue(new TypeError('Failed to fetch'));
    const err = await failureOf(predict('music', audio));
    expect(err.kind).toBe('network');
    expect(err.message).toMatch(/could not reach the genreai backend/i);
  });

  it('maps HTTP 413 file_too_large', async () => {
    fetchMock.mockResolvedValue(jsonResponse(errorBody('file_too_large', 'File exceeds the 100 MB upload limit.'), 413));
    const err = await failureOf(predict('music', audio));
    expect(err.kind).toBe('file_too_large');
    expect(err.status).toBe(413);
    expect(err.message).toBe('File exceeds the 100 MB upload limit.');
  });

  it('maps HTTP 400 empty_file', async () => {
    fetchMock.mockResolvedValue(jsonResponse(errorBody('empty_file', 'The uploaded file is empty.'), 400));
    const err = await failureOf(predict('music', audio));
    expect(err.kind).toBe('empty_file');
    expect(err.status).toBe(400);
  });

  it('maps HTTP 422 invalid_media and invalid_request', async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse(errorBody('invalid_media', 'The audio file could not be decoded.', 'It may be corrupt.'), 422));
    const media = await failureOf(predict('music', audio));
    expect(media.kind).toBe('invalid_media');
    expect(media.hint).toBe('It may be corrupt.');

    fetchMock.mockResolvedValueOnce(jsonResponse(errorBody('invalid_request', 'The request was invalid.'), 422));
    const request = await failureOf(predict('music', audio));
    expect(request.kind).toBe('invalid_request');
  });

  it('maps HTTP 415 unsupported_file_type', async () => {
    fetchMock.mockResolvedValue(jsonResponse(errorBody('unsupported_file_type', "Unsupported file type '.txt'."), 415));
    expect((await failureOf(predict('music', audio))).kind).toBe('unsupported_file');
  });

  it('maps HTTP 503 model_not_ready to the friendly missing-model message and keeps the backend detail', async () => {
    fetchMock.mockResolvedValue(
      jsonResponse(errorBody('model_not_ready', 'The music model is not available: No trained model found.', 'Run train_music_model'), 503),
    );
    const err = await failureOf(predict('music', audio));
    expect(err.kind).toBe('model_not_ready');
    expect(err.status).toBe(503);
    expect(err.message).toBe(
      'The music classification model has not been trained or configured yet. Please follow the model-training instructions.',
    );
    expect(err.detail).toMatch(/No trained model found/);
    expect(err.hint).toBe('Run train_music_model');
  });

  it('uses the video wording for a missing video model', async () => {
    fetchMock.mockResolvedValue(jsonResponse(errorBody('model_not_ready', 'x'), 503));
    const err = await failureOf(predict('video', new File([new Uint8Array(8)], 'clip.mp4')));
    expect(err.message).toMatch(/video classification model has not been trained/i);
  });

  it('treats ffmpeg_unavailable (503) as a server problem, not a missing model', async () => {
    fetchMock.mockResolvedValue(jsonResponse(errorBody('ffmpeg_unavailable', 'FFmpeg is not installed.'), 503));
    const err = await failureOf(predict('video', new File([new Uint8Array(8)], 'clip.mp4')));
    expect(err.kind).toBe('server');
    expect(err.message).toBe('FFmpeg is not installed.');
  });

  it('falls back to the HTTP status when the error body is not our JSON format', async () => {
    fetchMock.mockResolvedValue(new Response('<html>Payload Too Large</html>', { status: 413 }));
    const err = await failureOf(predict('music', audio));
    expect(err.kind).toBe('file_too_large');
    expect(err.message).toMatch(/too large/i);
  });

  it('rejects a 200 response with an unexpected shape', async () => {
    fetchMock.mockResolvedValue(jsonResponse({ hello: 'world' }));
    const err = await failureOf(predict('music', audio));
    expect(err.kind).toBe('unexpected');
  });

  it('rejects a 200 response that is not JSON', async () => {
    fetchMock.mockResolvedValue(new Response('<html></html>', { status: 200 }));
    expect((await failureOf(predict('music', audio))).kind).toBe('unexpected');
  });

  it('reports cancellation when the caller aborts', async () => {
    fetchMock.mockImplementation(
      (_url: string, init: RequestInit) =>
        new Promise((_resolve, reject) => {
          init.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')));
        }),
    );
    const controller = new AbortController();
    const pending = failureOf(predict('music', audio, controller.signal));
    controller.abort();
    expect((await pending).kind).toBe('cancelled');
  });
});
