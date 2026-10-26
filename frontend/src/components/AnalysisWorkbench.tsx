import { useEffect, type ReactNode } from 'react';
import { motion } from 'motion/react';
import { ScanSearch } from 'lucide-react';
import { useAnalysis } from '../hooks/useAnalysis';
import { modelFor, useHealth } from '../hooks/useHealth';
import { usePageTitle } from '../hooks/usePageTitle';
import type { AnalysisKind, MediaType } from '../types';
import { errorTitle } from '../utils/messages';
import { DEFAULT_MAX_UPLOAD_MB } from '../utils/validation';
import { ErrorMessage } from './ErrorMessage';
import { LoadingState } from './LoadingState';
import { ModelStatusBanner, TrainingSteps } from './ModelStatusBanner';
import { PredictionCard } from './PredictionCard';
import { UploadZone } from './UploadZone';

interface AnalysisWorkbenchProps {
  kind: AnalysisKind;
  mediaType: MediaType;
  title: string;
  intro: string;
  analyzeLabel: string;
  loadingLabel: string;
  loadingDetail: string;
  /** Extra honest notes shown above the uploader (e.g. the video model only sees frames). */
  notice?: ReactNode;
}

/** Shared page body for the Music and Video analysis pages. */
export function AnalysisWorkbench({
  kind,
  mediaType,
  title,
  intro,
  analyzeLabel,
  loadingLabel,
  loadingDetail,
  notice,
}: AnalysisWorkbenchProps) {
  usePageTitle(title);
  const { health, loading: healthLoading, error: healthError, refresh } = useHealth();
  const { file, phase, result, error, selectFile, removeFile, analyze, cancel, reset } = useAnalysis(kind);

  const status = modelFor(health, kind);
  // Block the button only when the backend explicitly says this model is not ready,
  // so a pointless large upload is avoided. If /api/health is unreachable we still let the
  // user try; the real request will then show the real error.
  const modelBlocked = status !== undefined && !status.ready;
  const maxMb = health?.max_upload_mb ?? DEFAULT_MAX_UPLOAD_MB;

  // If an analysis fails because the model is missing, refresh the banner too.
  useEffect(() => {
    if (error?.kind === 'model_not_ready') refresh();
  }, [error, refresh]);

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6 sm:py-14">
      <motion.header initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3 }} className="mb-8">
        <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">{title}</h1>
        <p className="mt-3 text-slate-600">{intro}</p>
      </motion.header>

      <div className="space-y-5">
        <ModelStatusBanner kind={kind} status={status} loading={healthLoading} healthError={healthError} onRecheck={refresh} />
        {notice}

        {phase === 'success' && result ? (
          <PredictionCard result={result} onReset={reset} />
        ) : (
          <>
            <UploadZone
              kind={mediaType}
              file={file}
              onSelect={selectFile}
              onRemove={removeFile}
              maxMb={maxMb}
              disabled={phase === 'loading'}
            />

            {phase === 'loading' && <LoadingState label={loadingLabel} detail={loadingDetail} onCancel={cancel} />}

            {phase === 'error' && error && (
              <ErrorMessage
                title={errorTitle(error.kind)}
                message={error.message}
                detail={error.detail}
                hint={error.hint}
                variant={error.kind === 'model_not_ready' ? 'warning' : 'error'}
                onRetry={error.kind === 'invalid_media' || error.kind === 'unsupported_file' ? undefined : analyze}
              >
                {/* When the banner above already lists the steps, don't repeat them. */}
                {error.kind === 'model_not_ready' && !modelBlocked && <TrainingSteps kind={kind} />}
              </ErrorMessage>
            )}

            {phase !== 'loading' && (
              <div className="flex flex-wrap items-center gap-3">
                <button type="button" className="btn-primary" onClick={analyze} disabled={!file || modelBlocked}>
                  <ScanSearch className="h-4 w-4" aria-hidden="true" />
                  {analyzeLabel}
                </button>
                {modelBlocked && <p className="text-sm text-amber-800">Analysis is unavailable until the model is trained (see above).</p>}
                {!file && !modelBlocked && <p className="text-sm text-slate-500">Choose a file to enable analysis.</p>}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
