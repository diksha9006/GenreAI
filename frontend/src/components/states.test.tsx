import { act, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ErrorMessage } from './ErrorMessage';
import { LoadingState } from './LoadingState';

describe('LoadingState', () => {
  afterEach(() => vi.useRealTimers());

  it('is announced as a status and shows the label and detail', () => {
    render(<LoadingState label="Analyzing your music…" detail="Running the model." />);
    expect(screen.getByRole('status')).toHaveTextContent('Analyzing your music…');
    expect(screen.getByText('Running the model.')).toBeInTheDocument();
  });

  it('shows real elapsed seconds', () => {
    vi.useFakeTimers();
    render(<LoadingState label="Working" />);
    expect(screen.getByText('Elapsed: 0s')).toBeInTheDocument();
    act(() => {
      vi.advanceTimersByTime(3000);
    });
    expect(screen.getByText('Elapsed: 3s')).toBeInTheDocument();
  });

  it('offers a cancel button when a handler is given', () => {
    const onCancel = vi.fn();
    render(<LoadingState label="Working" onCancel={onCancel} />);
    fireEvent.click(screen.getByRole('button', { name: /cancel/i }));
    expect(onCancel).toHaveBeenCalled();
  });
});

describe('ErrorMessage', () => {
  it('renders as an alert with title, message, backend detail and hint', () => {
    render(<ErrorMessage title="Model not available" message="Not trained." detail="No model found" hint="Run training" />);
    const alert = screen.getByRole('alert');
    expect(alert).toHaveTextContent('Model not available');
    expect(alert).toHaveTextContent('Not trained.');
    expect(alert).toHaveTextContent('Backend says: No model found');
    expect(alert).toHaveTextContent('Run training');
  });

  it('calls onRetry', () => {
    const onRetry = vi.fn();
    render(<ErrorMessage message="Failed" onRetry={onRetry} />);
    fireEvent.click(screen.getByRole('button', { name: /try again/i }));
    expect(onRetry).toHaveBeenCalled();
  });
});
