import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { healthFixture, musicResult } from '../test/fixtures';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return { ...actual, getHealth: vi.fn(), predict: vi.fn() };
});

import { ApiError, getHealth, predict } from '../services/api';
import { loadHistory } from '../services/history';
import MusicAnalysis from './MusicAnalysis';

const MISSING =
  'The music classification model has not been trained or configured yet. Please follow the model-training instructions.';

const user = () => userEvent.setup({ applyAccept: false });
const wav = () => new File([new Uint8Array(4096)], 'song.wav', { type: 'audio/wav' });

async function renderReady() {
  render(
    <MemoryRouter>
      <MusicAnalysis />
    </MemoryRouter>,
  );
  await screen.findByText(/model ready/i); // wait for the health check to finish
}

async function chooseFileAndAnalyze(u: ReturnType<typeof user>) {
  await u.upload(screen.getByLabelText('Choose audio file'), wav());
  await u.click(screen.getByRole('button', { name: /analyze music/i }));
}

describe('Music analysis page', () => {
  beforeEach(() => {
    vi.mocked(getHealth).mockReset();
    vi.mocked(predict).mockReset();
    vi.mocked(getHealth).mockResolvedValue(healthFixture({ musicReady: true }));
  });

  it('starts with an upload area and a disabled Analyze button', async () => {
    await renderReady();
    expect(screen.getByRole('heading', { level: 1, name: /music genre analysis/i })).toBeInTheDocument();
    expect(screen.getByText(/Supported formats: WAV, MP3, FLAC/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /analyze music/i })).toBeDisabled();
  });

  it('sends the chosen file to the backend and renders the real prediction', async () => {
    vi.mocked(predict).mockResolvedValue(musicResult);
    const u = user();
    await renderReady();
    await chooseFileAndAnalyze(u);

    expect(await screen.findByText('Predicted genre')).toBeInTheDocument();
    expect(vi.mocked(predict)).toHaveBeenCalledTimes(1);
    expect(vi.mocked(predict).mock.calls[0][0]).toBe('music');
    expect((vi.mocked(predict).mock.calls[0][1] as File).name).toBe('song.wav');

    expect(screen.getByTestId('confidence')).toHaveTextContent('87.3%');
    const top = within(screen.getByTestId('top-predictions')).getAllByRole('listitem');
    expect(top).toHaveLength(3);
    expect(top[0]).toHaveTextContent('Jazz');
  });

  it('records the completed analysis in session history', async () => {
    vi.mocked(predict).mockResolvedValue(musicResult);
    const u = user();
    await renderReady();
    expect(loadHistory()).toHaveLength(0);
    await chooseFileAndAnalyze(u);
    await screen.findByText('Predicted genre');
    expect(loadHistory()).toMatchObject([{ filename: 'song.wav', mediaType: 'audio', predictedGenre: 'Jazz', confidence: 0.8734 }]);
  });

  it('shows a loading indicator while waiting for the backend', async () => {
    vi.mocked(predict).mockReturnValue(new Promise(() => {})); // never resolves
    const u = user();
    await renderReady();
    await chooseFileAndAnalyze(u);

    expect(await screen.findByText(/analyzing your music/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /cancel/i })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /analyze music/i })).not.toBeInTheDocument();
  });

  it('shows the missing-model message and no prediction when the backend has no trained model', async () => {
    vi.mocked(predict).mockRejectedValue(
      new ApiError('model_not_ready', MISSING, {
        status: 503,
        code: 'model_not_ready',
        detail: 'The music model is not available: No trained model found.',
        hint: 'Run the training script.',
      }),
    );
    const u = user();
    await renderReady();
    await chooseFileAndAnalyze(u);

    expect(await screen.findByText(MISSING)).toBeInTheDocument();
    expect(screen.getByText(/No trained model found/)).toBeInTheDocument();
    expect(screen.queryByText('Predicted genre')).not.toBeInTheDocument();
    expect(loadHistory()).toHaveLength(0); // failed analyses are never recorded
  });

  it('shows backend errors such as 413 in plain language', async () => {
    vi.mocked(predict).mockRejectedValue(
      new ApiError('file_too_large', 'File exceeds the 100 MB upload limit.', { status: 413, code: 'file_too_large' }),
    );
    const u = user();
    await renderReady();
    await chooseFileAndAnalyze(u);

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('File too large');
    expect(alert).toHaveTextContent('File exceeds the 100 MB upload limit.');
  });

  it('shows a network error when the backend cannot be reached', async () => {
    vi.mocked(predict).mockRejectedValue(new ApiError('network', 'Could not reach the GenreAI backend at http://127.0.0.1:8000.'));
    const u = user();
    await renderReady();
    await chooseFileAndAnalyze(u);
    expect(await screen.findByText(/cannot reach the backend/i)).toBeInTheDocument();
  });

  it('lets the user analyze another file after a result', async () => {
    vi.mocked(predict).mockResolvedValue(musicResult);
    const u = user();
    await renderReady();
    await chooseFileAndAnalyze(u);
    await u.click(await screen.findByRole('button', { name: /analyze another file/i }));
    expect(screen.getByText(/drag and drop your audio file/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /analyze music/i })).toBeDisabled();
  });

  it('blocks analysis and explains how to train when /api/health says the model is not ready', async () => {
    vi.mocked(getHealth).mockResolvedValue(healthFixture({ musicReady: false }));
    const u = user();
    render(
      <MemoryRouter>
        <MusicAnalysis />
      </MemoryRouter>,
    );
    expect(await screen.findByText(MISSING)).toBeInTheDocument();
    expect(screen.getByText(/how to train the music model/i)).toBeInTheDocument();

    await u.upload(screen.getByLabelText('Choose audio file'), wav());
    expect(screen.getByRole('button', { name: /analyze music/i })).toBeDisabled();
    expect(vi.mocked(predict)).not.toHaveBeenCalled();
  });

  it('tells the user when the backend is not reachable at all', async () => {
    vi.mocked(getHealth).mockRejectedValue(new ApiError('network', 'Could not reach the GenreAI backend at http://127.0.0.1:8000.'));
    render(
      <MemoryRouter>
        <MusicAnalysis />
      </MemoryRouter>,
    );
    expect(await screen.findByText('Backend not reachable')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /re-check/i })).toBeInTheDocument();
  });
});
