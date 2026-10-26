import { useEffect, useState } from 'react';
import { motion } from 'motion/react';
import { X } from 'lucide-react';

interface LoadingStateProps {
  /** Main line, e.g. "Analyzing your music…" */
  label: string;
  /** Secondary line explaining what is happening. */
  detail?: string;
  onCancel?: () => void;
}

/** Announced to screen readers (role="status") and shows real elapsed time, not a fake progress bar. */
export function LoadingState({ label, detail, onCancel }: LoadingStateProps) {
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const id = setInterval(() => setElapsed((s) => s + 1), 1000);
    return () => clearInterval(id);
  }, []);

  return (
    <div role="status" aria-live="polite" className="card flex flex-col items-center gap-4 px-6 py-10 text-center">
      <div className="flex h-12 items-end gap-1.5" aria-hidden="true">
        {[0, 1, 2, 3, 4].map((i) => (
          <motion.span
            key={i}
            className="h-full w-1.5 origin-bottom rounded-full bg-gradient-to-t from-indigo-500 to-violet-400"
            animate={{ scaleY: [0.3, 1, 0.3] }}
            transition={{ duration: 1, repeat: Infinity, delay: i * 0.12, ease: 'easeInOut' }}
          />
        ))}
      </div>
      <div>
        <p className="text-base font-semibold text-slate-900">{label}</p>
        {detail && <p className="mt-1 text-sm text-slate-600">{detail}</p>}
        <p className="mt-2 text-xs text-slate-500">Elapsed: {elapsed}s</p>
      </div>
      {onCancel && (
        <button type="button" onClick={onCancel} className="btn-secondary py-1.5 text-xs">
          <X className="h-3.5 w-3.5" aria-hidden="true" />
          Cancel
        </button>
      )}
    </div>
  );
}
