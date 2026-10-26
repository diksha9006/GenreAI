import { fireEvent, render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { addHistoryEntry, loadHistory } from '../services/history';
import { musicResult, videoResult } from '../test/fixtures';
import History from './History';

const renderPage = () =>
  render(
    <MemoryRouter>
      <History />
    </MemoryRouter>,
  );

describe('History page', () => {
  it('shows an empty state and no clear button when nothing has been analyzed', () => {
    renderPage();
    expect(screen.getByText('No analyses yet')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /clear history/i })).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: /analyze music/i })).toHaveAttribute('href', '/music');
  });

  it('lists stored analyses with file, type, prediction, confidence and time', () => {
    addHistoryEntry(musicResult);
    addHistoryEntry(videoResult);
    renderPage();

    const rows = within(screen.getByRole('table')).getAllByRole('row');
    expect(rows).toHaveLength(3); // header + 2 entries, newest first
    expect(rows[1]).toHaveTextContent('clip.mp4');
    expect(rows[1]).toHaveTextContent('Video');
    expect(rows[1]).toHaveTextContent('Archery');
    expect(rows[1]).toHaveTextContent('64.0%');
    expect(rows[2]).toHaveTextContent('song.wav');
    expect(rows[2]).toHaveTextContent('Audio');
    expect(rows[2]).toHaveTextContent('Jazz');
    expect(rows[2]).toHaveTextContent('87.3%');
    expect(within(rows[2]).getAllByRole('cell').at(-1)?.textContent).toBeTruthy(); // timestamp
  });

  it('clears the history after confirmation', () => {
    addHistoryEntry(musicResult);
    renderPage();

    fireEvent.click(screen.getByRole('button', { name: /clear history/i }));
    // Nothing is deleted until the user confirms.
    expect(loadHistory()).toHaveLength(1);
    fireEvent.click(screen.getByRole('button', { name: /yes, clear all/i }));

    expect(screen.getByText('No analyses yet')).toBeInTheDocument();
    expect(loadHistory()).toEqual([]);
  });

  it('lets the user cancel clearing', () => {
    addHistoryEntry(musicResult);
    renderPage();
    fireEvent.click(screen.getByRole('button', { name: /clear history/i }));
    fireEvent.click(screen.getByRole('button', { name: /cancel/i }));
    expect(screen.getByRole('table')).toBeInTheDocument();
    expect(loadHistory()).toHaveLength(1);
  });
});
