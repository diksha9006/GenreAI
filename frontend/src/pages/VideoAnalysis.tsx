import { Film } from 'lucide-react';
import { AnalysisWorkbench } from '../components/AnalysisWorkbench';

export default function VideoAnalysis() {
  return (
    <AnalysisWorkbench
      kind="video"
      mediaType="video"
      title="Video Category Analysis"
      intro="Upload a video and the trained model will predict which of its learned categories the footage looks most like."
      analyzeLabel="Analyze video"
      loadingLabel="Processing your video…"
      loadingDetail="Sampling frames, extracting features and running the classifier. Longer videos take more time."
      notice={
        <div className="flex gap-3 rounded-2xl border border-indigo-100 bg-indigo-50/60 p-4 text-sm text-slate-700">
          <Film className="mt-0.5 h-5 w-5 shrink-0 text-indigo-600" aria-hidden="true" />
          <p>
            <span className="font-semibold text-slate-900">Frames only.</span> This classifier looks at a handful of individual
            frames and averages the result. It does not understand motion, timing or the audio track, so it is not true video
            action recognition. It can only name categories it was trained on.
          </p>
        </div>
      }
    />
  );
}
