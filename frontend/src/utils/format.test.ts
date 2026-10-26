import { describe, expect, it } from 'vitest';
import { formatBytes, formatDuration, formatPercent, toPercent } from './format';

describe('format helpers', () => {
  it('converts 0–1 fractions to percentages for display only', () => {
    expect(toPercent(0.5)).toBe(50);
    expect(formatPercent(0.8734)).toBe('87.3%');
    expect(formatPercent(0.0801)).toBe('8.0%');
    expect(formatPercent(1)).toBe('100.0%');
  });

  it('does not treat a small value as an already-converted percentage', () => {
    // 0.5 from the backend means 50%, never 0.5%.
    expect(formatPercent(0.5)).toBe('50.0%');
  });

  it('clamps and handles bad numbers', () => {
    expect(formatPercent(1.0004)).toBe('100.0%');
    expect(formatPercent(Number.NaN)).toBe('—');
  });

  it('formats file sizes and durations', () => {
    expect(formatBytes(500)).toBe('500 B');
    expect(formatBytes(1536)).toBe('1.5 KB');
    expect(formatBytes(5 * 1024 * 1024)).toBe('5.0 MB');
    expect(formatDuration(125)).toBe('2m 5s');
    expect(formatDuration(9)).toBe('9s');
  });
});
