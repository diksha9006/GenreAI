import { Link } from 'react-router-dom';
import { AlertTriangle, ArrowRight } from 'lucide-react';
import { usePageTitle } from '../hooks/usePageTitle';

/** The pipelines below describe what backend/app/services/*.py actually does. */
const MUSIC_STEPS = [
  'The file is checked (extension, real file signature, size) and decoded. FFmpeg is used as a fallback for tricky files.',
  'A 30-second excerpt from the middle of the track is analyzed, like the 30-second clips in the GTZAN dataset.',
  'The excerpt is cut into overlapping 3-second windows (a new window every 1.5 seconds).',
  'Each window becomes a mel spectrogram (128 mel bands at 22,050 Hz): an image of how the sound’s frequencies change over time.',
  'A convolutional neural network scores every window, and the scores are averaged into one probability per genre.',
];

const VIDEO_STEPS = [
  'The file is checked and opened. If it cannot be read directly, FFmpeg re-encodes it first.',
  'A set of frames is sampled from the video (16 by default).',
  'A frozen MobileNetV2 network turns each frame into a feature vector.',
  'A small trained classifier scores every frame, and the scores are averaged into one probability per category.',
  'Motion, timing and the audio track are never used. This is frame classification, not video-action recognition.',
];

function Pipeline({ title, steps, to, cta }: { title: string; steps: string[]; to: string; cta: string }) {
  return (
    <section className="card p-6 sm:p-8">
      <h2 className="text-xl font-bold text-slate-900">{title}</h2>
      <ol className="mt-5 space-y-4">
        {steps.map((s, i) => (
          <li key={s} className="flex gap-3">
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-indigo-600 to-violet-600 text-xs font-bold text-white">
              {i + 1}
            </span>
            <p className="text-sm text-slate-700">{s}</p>
          </li>
        ))}
      </ol>
      <Link to={to} className="mt-6 inline-flex items-center gap-1.5 text-sm font-semibold text-indigo-700 hover:underline">
        {cta} <ArrowRight className="h-4 w-4" aria-hidden="true" />
      </Link>
    </section>
  );
}

export default function HowItWorks() {
  usePageTitle('How it works');
  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 sm:py-14">
      <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">How GenreAI works</h1>
      <p className="mt-3 max-w-2xl text-slate-600">
        This website is only the front end. The files you choose are sent to the GenreAI backend, which runs deep learning
        models that you trained yourself. The page then shows exactly what the backend returned.
      </p>

      <div className="mt-8 space-y-6">
        <Pipeline title="Music: from sound to genre" steps={MUSIC_STEPS} to="/music" cta="Try the music analyzer" />
        <Pipeline title="Video: from frames to category" steps={VIDEO_STEPS} to="/video" cta="Try the video analyzer" />

        <section className="rounded-2xl border border-amber-200 bg-amber-50 p-6 text-amber-950">
          <h2 className="flex items-center gap-2 text-lg font-bold">
            <AlertTriangle className="h-5 w-5 text-amber-600" aria-hidden="true" />
            Things to keep in mind
          </h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-sm">
            <li>
              A model can only name the genres or categories it was trained on. The usual music dataset (GTZAN) covers just ten
              Western genres.
            </li>
            <li>
              “Confidence” is the model’s own score. A model can be confidently wrong, especially on audio or video unlike its
              training data.
            </li>
            <li>If a model has not been trained yet, the app tells you so. It never shows made-up predictions.</li>
          </ul>
        </section>
      </div>
    </div>
  );
}
