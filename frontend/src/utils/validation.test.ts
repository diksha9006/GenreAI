import { describe, expect, it } from 'vitest';
import { getExtension, validateFile } from './validation';

function fileOf(name: string, size = 1024, type = ''): File {
  const f = new File([new Uint8Array(Math.min(size, 16))], name, { type });
  Object.defineProperty(f, 'size', { value: size });
  return f;
}

describe('validateFile', () => {
  it('accepts supported audio formats', () => {
    for (const name of ['a.wav', 'a.MP3', 'a.flac']) {
      expect(validateFile(fileOf(name), 'audio').valid).toBe(true);
    }
  });

  it('accepts supported video formats', () => {
    for (const name of ['a.mp4', 'a.mov', 'a.avi', 'a.webm']) {
      expect(validateFile(fileOf(name), 'video').valid).toBe(true);
    }
  });

  it('rejects an unsupported extension and lists the accepted ones', () => {
    const r = validateFile(fileOf('notes.txt'), 'audio');
    expect(r.valid).toBe(false);
    expect(r.message).toMatch(/unsupported file type/i);
    expect(r.hint).toMatch(/WAV, MP3, FLAC/);
  });

  it('points to the other analyzer when audio is given to the video page', () => {
    const r = validateFile(fileOf('song.mp3'), 'video');
    expect(r.valid).toBe(false);
    expect(r.hint).toMatch(/audio/i);
  });

  it('rejects empty files', () => {
    const r = validateFile(fileOf('a.wav', 0), 'audio');
    expect(r.valid).toBe(false);
    expect(r.message).toMatch(/empty/i);
  });

  it('rejects files over the size limit but allows files exactly at it', () => {
    expect(validateFile(fileOf('a.wav', 100 * 1024 * 1024 + 1), 'audio', 100).valid).toBe(false);
    expect(validateFile(fileOf('a.wav', 100 * 1024 * 1024), 'audio', 100).valid).toBe(true);
  });

  it('rejects non-media MIME types like the backend does', () => {
    expect(validateFile(fileOf('a.wav', 1024, 'text/html'), 'audio').valid).toBe(false);
    expect(validateFile(fileOf('a.wav', 1024, 'application/octet-stream'), 'audio').valid).toBe(true);
  });
});

describe('getExtension', () => {
  it('handles paths, multiple dots and no extension', () => {
    expect(getExtension('C:\\music\\my.song.FLAC')).toBe('.flac');
    expect(getExtension('README')).toBe('');
    expect(getExtension('.wav')).toBe('');
  });
});
