import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { healthFixture, videoResult } from '../test/fixtures';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return { ...actual, getHealth: vi.fn(), predict: vi.fn() };
});

import { ApiError, getHealth, predict } from '../services/api';
import VideoAnalysis from './VideoAnalysis';

const mp4 = () => new File([new Uint8Array(4096)], 'clip.mp4', { type: 'video/mp4' });

const renderPage = () =>
  render(
    <MemoryRouter>
      <VideoAnalysis />
    </MemoryRouter>,
  );

describe('Video analysis page', () => {
  beforeEach(() => {
    vi.mocked(getHealth).mockReset();
    vi.mocked(predict).mockReset();
    vi.mocked(getHealth).mockResolvedValue(healthFixture({ musicReady: true, videoReady: true }));
  });

  it('states that only frames are analyzed and lists the supported formats', async () => {
    renderPage();
    expect(screen.getByText(/frames only/i)).toBeInTheDocument();
    expect(screen.getByText(/not true video\s+action recognition/i)).toBeInTheDocument();
    expect(screen.getByText(/Supported formats: MP4, MOV, AVI, WEBM/)).toBeInTheDocument();
    await screen.findByText(/model ready/i);
  });

  it('uploads to the video endpoint and renders the real category prediction', async () => {
    vi.mocked(predict).mockResolvedValue(videoResult);
    const u = userEvent.setup({ applyAccept: false });
    renderPage();
    await screen.findByText(/model ready/i);

    await u.upload(screen.getByLabelText('Choose video file'), mp4());
    await u.click(screen.getByRole('button', { name: /analyze video/i }));

    expect(await screen.findByText('Predicted category')).toBeInTheDocument();
    expect(vi.mocked(predict).mock.calls[0][0]).toBe('video');
    expect(screen.getByTestId('confidence')).toHaveTextContent('64.0%');
    expect(screen.getByText(/classifies a handful of individual frames/i)).toBeInTheDocument();
  });

  it('explains what is needed when the video model is missing', async () => {
    vi.mocked(getHealth).mockResolvedValue(healthFixture({ musicReady: true, videoReady: false }));
    renderPage();
    expect(await screen.findByText(/video classification model has not been trained/i)).toBeInTheDocument();
    expect(screen.getByText(/how to train the video model/i)).toBeInTheDocument();
    expect(screen.getByText(/at least 10 videos per category/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /analyze video/i })).toBeDisabled();
  });

  it('shows the missing-model error returned by the video endpoint', async () => {
    vi.mocked(predict).mockRejectedValue(
      new ApiError('model_not_ready', 'The video classification model has not been trained or configured yet. Please follow the model-training instructions.', {
        status: 503,
        code: 'model_not_ready',
      }),
    );
    const u = userEvent.setup({ applyAccept: false });
    renderPage();
    await screen.findByText(/model ready/i);
    await u.upload(screen.getByLabelText('Choose video file'), mp4());
    await u.click(screen.getByRole('button', { name: /analyze video/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/video classification model has not been trained/i);
    expect(screen.queryByText('Predicted category')).not.toBeInTheDocument();
  });
});
