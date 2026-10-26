import { describe, expect, it } from 'vitest';
import { musicResult, videoResult } from '../test/fixtures';
import { addHistoryEntry, clearHistory, loadHistory } from './history';

describe('session history', () => {
  it('starts empty (no fake entries)', () => {
    expect(loadHistory()).toEqual([]);
  });

  it('records real results with file name, media type, genre, confidence and timestamp', () => {
    const entry = addHistoryEntry(musicResult);
    expect(entry).toMatchObject({
      filename: 'song.wav',
      mediaType: 'audio',
      predictedGenre: 'Jazz',
      confidence: 0.8734, // stored exactly as the backend returned it
    });
    expect(Number.isNaN(Date.parse(entry.timestamp))).toBe(false);
    expect(loadHistory()).toHaveLength(1);
  });

  it('keeps newest first', () => {
    addHistoryEntry(musicResult);
    addHistoryEntry(videoResult);
    expect(loadHistory().map((e) => e.filename)).toEqual(['clip.mp4', 'song.wav']);
  });

  it('can be cleared', () => {
    addHistoryEntry(musicResult);
    clearHistory();
    expect(loadHistory()).toEqual([]);
  });

  it('ignores corrupted storage instead of crashing', () => {
    sessionStorage.setItem('genreai.history.v1', '{not json');
    expect(loadHistory()).toEqual([]);
    sessionStorage.setItem('genreai.history.v1', JSON.stringify([{ nope: true }]));
    expect(loadHistory()).toEqual([]);
  });

  it('keeps at most 50 entries', () => {
    for (let i = 0; i < 55; i += 1) addHistoryEntry({ ...musicResult, filename: `song-${i}.wav` });
    const entries = loadHistory();
    expect(entries).toHaveLength(50);
    expect(entries[0].filename).toBe('song-54.wav');
  });
});
