import { fireEvent, render, screen, within } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { musicResult, videoResult } from '../test/fixtures';
import { PredictionCard } from './PredictionCard';

describe('PredictionCard', () => {
  it('shows the predicted genre and converts the 0–1 confidence to a percentage', () => {
    render(<PredictionCard result={musicResult} onReset={vi.fn()} />);
    expect(screen.getByText('Predicted genre')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /top three predictions/i })).toBeInTheDocument();
    expect(screen.getByTestId('confidence')).toHaveTextContent('87.3%');
    expect(screen.queryByText('0.87%')).not.toBeInTheDocument();
  });

  it('lists exactly the top three predictions returned by the backend', () => {
    render(<PredictionCard result={musicResult} onReset={vi.fn()} />);
    const items = within(screen.getByTestId('top-predictions')).getAllByRole('listitem');
    expect(items).toHaveLength(3);
    expect(items[0]).toHaveTextContent('Jazz');
    expect(items[0]).toHaveTextContent('87.3%');
    expect(items[1]).toHaveTextContent('Blues');
    expect(items[1]).toHaveTextContent('8.0%');
    expect(items[2]).toHaveTextContent('Classical');
    expect(items[2]).toHaveTextContent('3.1%');
  });

  it('provides every class probability in an accessible table', () => {
    render(<PredictionCard result={musicResult} onReset={vi.fn()} />);
    const table = screen.getByRole('table', { name: /probability for each class/i });
    expect(within(table).getAllByRole('row')).toHaveLength(1 + musicResult.probabilities.length);
    expect(within(table).getByRole('row', { name: /rock/i })).toHaveTextContent('1.5%');
  });

  it('shows the backend details, model name and confidence note', () => {
    render(<PredictionCard result={musicResult} onReset={vi.fn()} />);
    expect(screen.getByText(/GenreAI Mel-CNN/)).toBeInTheDocument();
    expect(screen.getByText('Length 3m 5s')).toBeInTheDocument();
    expect(screen.getByText('19 audio windows')).toBeInTheDocument();
    expect(screen.getByText(/not the probability that the prediction is correct/i)).toBeInTheDocument();
  });

  it('uses "category" wording and states the frames-only limitation for video', () => {
    render(<PredictionCard result={videoResult} onReset={vi.fn()} />);
    expect(screen.getByText('Predicted category')).toBeInTheDocument();
    expect(screen.getByTestId('confidence')).toHaveTextContent('64.0%');
    expect(screen.getByText('16 video frames')).toBeInTheDocument();
    expect(screen.getByText(/classifies a handful of individual frames/i)).toBeInTheDocument();
  });

  it('calls onReset from "Analyze another file"', () => {
    const onReset = vi.fn();
    render(<PredictionCard result={musicResult} onReset={onReset} />);
    fireEvent.click(screen.getByRole('button', { name: /analyze another file/i }));
    expect(onReset).toHaveBeenCalled();
  });
});
