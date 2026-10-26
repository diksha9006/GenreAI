import type { ReactNode } from 'react';
import { AlertTriangle, RefreshCw, XCircle } from 'lucide-react';

interface ErrorMessageProps {
  title?: string;
  message: string;
  /** The backend's own wording, shown smaller when we display a friendlier headline. */
  detail?: string;
  /** Extra advice, e.g. which formats are accepted. */
  hint?: string;
  /** "warning" is used for states the user can fix (like a missing model), "error" for failures. */
  variant?: 'error' | 'warning';
  onRetry?: () => void;
  retryLabel?: string;
  children?: ReactNode;
}

export function ErrorMessage({
  title,
  message,
  detail,
  hint,
  variant = 'error',
  onRetry,
  retryLabel = 'Try again',
  children,
}: ErrorMessageProps) {
  const warning = variant === 'warning';
  const Icon = warning ? AlertTriangle : XCircle;

  return (
    <div
      role="alert"
      className={`rounded-2xl border p-4 sm:p-5 ${
        warning ? 'border-amber-200 bg-amber-50 text-amber-950' : 'border-rose-200 bg-rose-50 text-rose-950'
      }`}
    >
      <div className="flex gap-3">
        <Icon className={`mt-0.5 h-5 w-5 shrink-0 ${warning ? 'text-amber-600' : 'text-rose-600'}`} aria-hidden="true" />
        <div className="min-w-0 flex-1 space-y-1.5 text-sm">
          {title && <p className="font-semibold">{title}</p>}
          <p>{message}</p>
          {detail && <p className="text-xs opacity-80">Backend says: {detail}</p>}
          {hint && <p className="text-xs opacity-80">{hint}</p>}
          {children}
          {onRetry && (
            <button type="button" onClick={onRetry} className="btn-secondary mt-2 px-3 py-1.5 text-xs">
              <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
              {retryLabel}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
