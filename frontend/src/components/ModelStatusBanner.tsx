import { CheckCircle2, Loader2 } from 'lucide-react';
import { API_BASE_URL, type ApiError } from '../services/api';
import type { AnalysisKind, ModelStatus } from '../types';
import { MISSING_MODEL_MESSAGE } from '../utils/messages';
import { ErrorMessage } from './ErrorMessage';

interface ModelStatusBannerProps {
  kind: AnalysisKind;
  /** Status of this analyzer's model from GET /api/health (undefined until loaded). */
  status?: ModelStatus;
  loading: boolean;
  /** Set when GET /api/health itself failed. */
  healthError: ApiError | null;
  onRecheck: () => void;
}

/** Steps come from the backend's own hints and datasets/README.md. */
export function TrainingSteps({ kind }: { kind: AnalysisKind }) {
  return (
    <details className="mt-2 rounded-xl bg-white/70 p-3 text-xs">
      <summary className="cursor-pointer font-semibold">How to train the {kind} model</summary>
      {kind === 'music' ? (
        <ol className="mt-2 list-decimal space-y-1 pl-5">
          <li>
            Download the GTZAN dataset yourself (see <code>datasets/README.md</code>) and extract it into{' '}
            <code>datasets/gtzan</code>.
          </li>
          <li>
            Open a terminal in the <code>backend</code> folder and activate its virtual environment.
          </li>
          <li>
            Run: <code>python -m scripts.train_music_model --dataset-dir ..\datasets\gtzan</code>
          </li>
          <li>Come back here and click “Re-check”. No backend restart is needed.</li>
        </ol>
      ) : (
        <ol className="mt-2 list-decimal space-y-1 pl-5">
          <li>
            Assemble a labelled folder: <code>datasets/video/&lt;category&gt;/clip.mp4</code> with at least 2 categories and at
            least 10 videos per category (30+ recommended). See <code>datasets/README.md</code>.
          </li>
          <li>
            Open a terminal in the <code>backend</code> folder and activate its virtual environment.
          </li>
          <li>
            Run:{' '}
            <code>python -m scripts.train_video_model --dataset-dir ..\datasets\video --download-backbone</code>
          </li>
          <li>Come back here and click “Re-check”. No backend restart is needed.</li>
        </ol>
      )}
      {kind === 'video' && (
        <p className="mt-2">
          The video model classifies sampled frames only; it does not model motion or audio, so train it on categories that
          look different frame by frame.
        </p>
      )}
    </details>
  );
}

/**
 * Tells the user, before they upload anything, whether the backend is reachable and whether its
 * model for this page is actually trained. All information comes from GET /api/health.
 */
export function ModelStatusBanner({ kind, status, loading, healthError, onRecheck }: ModelStatusBannerProps) {
  if (loading && !status && !healthError) {
    return (
      <p className="flex items-center gap-2 text-sm text-slate-600" role="status">
        <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
        Checking the backend…
      </p>
    );
  }

  if (healthError) {
    return (
      <ErrorMessage
        variant="warning"
        title="Backend not reachable"
        message={healthError.message}
        hint={`Expected backend address: ${API_BASE_URL}`}
        onRetry={onRecheck}
        retryLabel="Re-check"
      />
    );
  }

  if (!status) return null;

  if (!status.ready) {
    return (
      <ErrorMessage
        variant="warning"
        title="Model not ready"
        message={MISSING_MODEL_MESSAGE[kind]}
        detail={status.message}
        onRetry={onRecheck}
        retryLabel="Re-check"
      >
        <TrainingSteps kind={kind} />
      </ErrorMessage>
    );
  }

  return (
    <p className="flex flex-wrap items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-900">
      <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" aria-hidden="true" />
      <span>
        Model ready: {status.name}. Knows {status.genres.length} {kind === 'music' ? 'genres' : 'categories'}
        {status.genres.length > 0 ? ` (${status.genres.join(', ')})` : ''}.
      </span>
    </p>
  );
}
