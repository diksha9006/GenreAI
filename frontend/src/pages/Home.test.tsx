import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { healthFixture } from '../test/fixtures';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return { ...actual, getHealth: vi.fn() };
});

import { ApiError, getHealth } from '../services/api';
import Home from './Home';

const renderHome = () =>
  render(
    <MemoryRouter>
      <Home />
    </MemoryRouter>,
  );

describe('Home page', () => {
  beforeEach(() => {
    vi.mocked(getHealth).mockReset();
    vi.mocked(getHealth).mockResolvedValue(healthFixture({ musicReady: true, videoReady: false }));
  });

  it('renders the headline, description and both analyzer cards', async () => {
    renderHome();
    expect(screen.getByRole('heading', { level: 1, name: 'Discover the Genre Behind Every Sound and Scene.' })).toBeInTheDocument();
    expect(screen.getByText(/college Deep Learning project/i)).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Music Classification' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Video Classification' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'How it works' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /built to be trustworthy/i })).toBeInTheDocument();
    await screen.findByText('Model ready'); // let the health request settle
  });

  it('links the cards to the analyzer pages', async () => {
    renderHome();
    expect(screen.getByRole('link', { name: /music classification/i })).toHaveAttribute('href', '/music');
    expect(screen.getByRole('link', { name: /video classification/i })).toHaveAttribute('href', '/video');
    await screen.findByText('Model ready');
  });

  it('shows the real readiness of each model from the backend', async () => {
    renderHome();
    expect(await screen.findByText('Model ready')).toBeInTheDocument();
    expect(screen.getByText('Model not trained yet')).toBeInTheDocument();
  });

  it('says the backend is offline when it cannot be reached', async () => {
    vi.mocked(getHealth).mockRejectedValue(new ApiError('network', 'Could not reach the GenreAI backend'));
    renderHome();
    expect(await screen.findAllByText('Backend offline')).toHaveLength(2);
  });
});
