import { fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { UploadZone } from './UploadZone';

// applyAccept:false lets us upload a wrong file type so OUR validation (not the browser's) is tested.
const setup = () => userEvent.setup({ applyAccept: false });
const wav = () => new File([new Uint8Array(2048)], 'song.wav', { type: 'audio/wav' });

describe('UploadZone', () => {
  it('shows supported formats and the size limit', () => {
    render(<UploadZone kind="audio" file={null} onSelect={vi.fn()} onRemove={vi.fn()} maxMb={100} />);
    expect(screen.getByText(/Supported formats: WAV, MP3, FLAC/)).toBeInTheDocument();
    expect(screen.getByText(/up to 100 MB/)).toBeInTheDocument();
  });

  it('accepts a valid file picked with the file picker', async () => {
    const onSelect = vi.fn();
    const user = setup();
    render(<UploadZone kind="audio" file={null} onSelect={onSelect} onRemove={vi.fn()} />);
    const file = wav();
    await user.upload(screen.getByLabelText('Choose audio file'), file);
    expect(onSelect).toHaveBeenCalledWith(file);
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('rejects an unsupported file type with a clear message', async () => {
    const onSelect = vi.fn();
    const user = setup();
    render(<UploadZone kind="audio" file={null} onSelect={onSelect} onRemove={vi.fn()} />);
    await user.upload(screen.getByLabelText('Choose audio file'), new File(['x'], 'notes.txt', { type: 'text/plain' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/unsupported file type/i);
    expect(onSelect).not.toHaveBeenCalled();
  });

  it('rejects an empty file', async () => {
    const onSelect = vi.fn();
    const user = setup();
    render(<UploadZone kind="audio" file={null} onSelect={onSelect} onRemove={vi.fn()} />);
    await user.upload(screen.getByLabelText('Choose audio file'), new File([], 'empty.wav', { type: 'audio/wav' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/empty/i);
    expect(onSelect).not.toHaveBeenCalled();
  });

  it('rejects a file over the size limit', async () => {
    const onSelect = vi.fn();
    const user = setup();
    render(<UploadZone kind="audio" file={null} onSelect={onSelect} onRemove={vi.fn()} maxMb={1} />);
    const big = new File([new Uint8Array(8)], 'big.wav', { type: 'audio/wav' });
    Object.defineProperty(big, 'size', { value: 2 * 1024 * 1024 });
    await user.upload(screen.getByLabelText('Choose audio file'), big);
    expect(await screen.findByRole('alert')).toHaveTextContent(/larger than the 1 MB/i);
    expect(onSelect).not.toHaveBeenCalled();
  });

  it('accepts a dropped file', () => {
    const onSelect = vi.fn();
    render(<UploadZone kind="audio" file={null} onSelect={onSelect} onRemove={vi.fn()} />);
    const file = wav();
    fireEvent.drop(screen.getByRole('button', { name: /upload audio file/i }), { dataTransfer: { files: [file] } });
    expect(onSelect).toHaveBeenCalledWith(file);
  });

  it('opens the file picker from the keyboard', async () => {
    const clickSpy = vi.spyOn(HTMLInputElement.prototype, 'click');
    const user = setup();
    render(<UploadZone kind="video" file={null} onSelect={vi.fn()} onRemove={vi.fn()} />);
    screen.getByRole('button', { name: /upload video file/i }).focus();
    await user.keyboard('{Enter}');
    expect(clickSpy).toHaveBeenCalled();
    clickSpy.mockRestore();
  });

  it('shows name, size, preview and Replace / Remove controls once a file is chosen', async () => {
    const onRemove = vi.fn();
    const user = setup();
    const { container } = render(<UploadZone kind="audio" file={wav()} onSelect={vi.fn()} onRemove={onRemove} />);
    expect(screen.getByText('song.wav')).toBeInTheDocument();
    expect(screen.getByText('2.0 KB')).toBeInTheDocument();
    expect(container.querySelector('audio')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /replace/i })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /remove/i }));
    expect(onRemove).toHaveBeenCalled();
  });

  it('uses a video element for the video preview', () => {
    const { container } = render(
      <UploadZone kind="video" file={new File([new Uint8Array(10)], 'clip.mp4', { type: 'video/mp4' })} onSelect={vi.fn()} onRemove={vi.fn()} />,
    );
    expect(container.querySelector('video')).toBeInTheDocument();
  });
});
