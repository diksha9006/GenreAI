import { motion } from 'motion/react';
import { Clock, Info, RotateCcw, Trophy } from 'lucide-react';
import type { PredictionResponse } from '../types';
import { detailNumber, detailString, formatDuration, formatMs, formatPercent, toPercent } from '../utils/format';
import { ProbabilityChart } from './ProbabilityChart';

interface PredictionCardProps {
  result: PredictionResponse;
  onReset: () => void;
}

/** Renders ONE real prediction returned by the backend. Nothing here is generated locally. */
export function PredictionCard({ result, onReset }: PredictionCardProps) {
  const isVideo = result.media_type === 'video';
  const label = isVideo ? 'category' : 'genre';
  const d = result.details;

  // Details differ per endpoint, so each value is read defensively and shown only if present.
  const facts: string[] = [];
  const total = detailNumber(d, isVideo ? 'video_duration_seconds' : 'total_duration_seconds');
  if (total !== undefined) facts.push(`Length ${formatDuration(total)}`);
  const analyzedSeconds = detailNumber(d, 'analyzed_seconds');
  if (analyzedSeconds !== undefined) facts.push(`${formatDuration(analyzedSeconds)} analyzed`);
  const windows = detailNumber(d, 'windows_analyzed');
  if (windows !== undefined) facts.push(`${windows} audio windows`);
  const frames = detailNumber(d, 'frames_analyzed');
  if (frames !== undefined) facts.push(`${frames} video frames`);

  const analysisNote = detailString(d, 'analysis_note');

  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35 }}
      aria-labelledby="result-heading"
      className="space-y-6"
    >
      <div className="card overflow-hidden">
        <div className="bg-gradient-to-br from-indigo-600 to-violet-600 p-6 text-white sm:p-8">
          <p className="flex items-center gap-2 text-sm font-medium text-indigo-100">
            <Trophy className="h-4 w-4" aria-hidden="true" />
            <span id="result-heading">Predicted {label}</span>
          </p>
          <p className="mt-2 break-words text-4xl font-bold tracking-tight sm:text-5xl">{result.predicted_genre}</p>
          <div className="mt-5 max-w-sm">
            <div className="flex items-baseline justify-between">
              <span className="text-sm text-indigo-100">Model confidence</span>
              <span className="text-2xl font-semibold" data-testid="confidence">
                {formatPercent(result.confidence)}
              </span>
            </div>
            <div className="mt-2 h-2 overflow-hidden rounded-full bg-white/25" aria-hidden="true">
              <motion.div
                className="h-full rounded-full bg-white"
                initial={{ width: 0 }}
                animate={{ width: `${Math.min(100, Math.max(0, toPercent(result.confidence)))}%` }}
                transition={{ duration: 0.7, ease: 'easeOut' }}
              />
            </div>
          </div>
        </div>

        <div className="space-y-6 p-6 sm:p-8">
          <div>
            <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Top three predictions</h3>
            <ol className="mt-3 space-y-3" data-testid="top-predictions">
              {result.top_predictions.slice(0, 3).map((p, i) => (
                <li key={p.genre} className="flex items-center gap-3">
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-indigo-50 text-xs font-bold text-indigo-700">
                    {i + 1}
                  </span>
                  <span className="w-28 shrink-0 truncate text-sm font-medium text-slate-900 sm:w-36" title={p.genre}>
                    {p.genre}
                  </span>
                  <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100" aria-hidden="true">
                    <div
                      className={`h-full rounded-full ${i === 0 ? 'bg-indigo-600' : 'bg-indigo-300'}`}
                      style={{ width: `${Math.min(100, Math.max(0, toPercent(p.probability)))}%` }}
                    />
                  </div>
                  <span className="w-14 shrink-0 text-right text-sm tabular-nums text-slate-700">{formatPercent(p.probability)}</span>
                </li>
              ))}
            </ol>
          </div>

          <div>
            <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Probability for every {label}</h3>
            <div className="mt-3">
              <ProbabilityChart data={result.probabilities} highlight={result.predicted_genre} />
            </div>
          </div>

          <dl className="flex flex-wrap gap-x-6 gap-y-2 border-t border-slate-100 pt-4 text-xs text-slate-600">
            <div>
              <dt className="inline font-semibold">File: </dt>
              <dd className="inline break-all">{result.filename}</dd>
            </div>
            <div>
              <dt className="inline font-semibold">Model: </dt>
              <dd className="inline">{result.model_name}</dd>
            </div>
            <div className="flex items-center gap-1">
              <Clock className="h-3.5 w-3.5" aria-hidden="true" />
              <dt className="sr-only">Processing time</dt>
              <dd>{formatMs(result.processing_ms)}</dd>
            </div>
            {facts.map((f) => (
              <div key={f}>
                <dd>{f}</dd>
              </div>
            ))}
          </dl>
        </div>
      </div>

      <div className="flex gap-3 rounded-2xl border border-slate-200 bg-white p-4 text-sm text-slate-700">
        <Info className="mt-0.5 h-5 w-5 shrink-0 text-indigo-600" aria-hidden="true" />
        <div className="space-y-1.5">
          <p>{result.confidence_note}</p>
          {isVideo && (
            <p>
              {analysisNote ??
                'Only sampled video frames are analyzed. This is not true video-action recognition: motion, timing and the audio track are not used.'}
            </p>
          )}
        </div>
      </div>

      <button type="button" onClick={onReset} className="btn-primary">
        <RotateCcw className="h-4 w-4" aria-hidden="true" />
        Analyze another file
      </button>
    </motion.section>
  );
}
