import { Link } from 'react-router-dom';
import { motion } from 'motion/react';
import {
  ArrowRight,
  BarChart3,
  Clock,
  Eye,
  Gauge,
  History as HistoryIcon,
  Music,
  ShieldCheck,
  Upload,
  Video,
  Cpu,
} from 'lucide-react';
import { modelFor, useHealth } from '../hooks/useHealth';
import { usePageTitle } from '../hooks/usePageTitle';
import type { AnalysisKind, HealthResponse } from '../types';
import type { ApiError } from '../services/api';

/** Small live badge showing whether the backend's model for this analyzer is trained. */
function ReadinessBadge({
  kind,
  health,
  loading,
  error,
}: {
  kind: AnalysisKind;
  health: HealthResponse | null;
  loading: boolean;
  error: ApiError | null;
}) {
  const status = modelFor(health, kind);
  let text = 'Checking backend…';
  let style = 'bg-slate-100 text-slate-600';
  if (!loading) {
    if (error) {
      text = 'Backend offline';
      style = 'bg-rose-50 text-rose-800';
    } else if (status?.ready) {
      text = 'Model ready';
      style = 'bg-emerald-50 text-emerald-800';
    } else if (status) {
      text = 'Model not trained yet';
      style = 'bg-amber-50 text-amber-900';
    }
  }
  return <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-xs font-medium ${style}`}>{text}</span>;
}

const STEPS = [
  { icon: Upload, title: 'Upload', text: 'Drop in an audio file (WAV, MP3, FLAC) or a video (MP4, MOV, AVI, WebM).' },
  { icon: Cpu, title: 'Analyze', text: 'Your own trained neural network studies spectrograms or sampled video frames.' },
  { icon: BarChart3, title: 'Review', text: 'See the predicted label, the model’s confidence, the top three guesses and every probability.' },
];

const FEATURES = [
  { icon: Cpu, title: 'Real deep learning', text: 'A convolutional network for music and a MobileNetV2-based classifier for video frames, trained by you.' },
  { icon: BarChart3, title: 'Full probability view', text: 'Top-three predictions plus a chart of every class so you can see how sure, or unsure, the model is.' },
  { icon: Gauge, title: 'Honest confidence', text: 'Every result carries the backend’s note that confidence is not the same as accuracy.' },
  { icon: Eye, title: 'No pretending', text: 'If a model is not trained, the app says so instead of showing made-up results.' },
  { icon: ShieldCheck, title: 'Files stay with your backend', text: 'Uploads go only to the backend you run, and its temporary copy is deleted after analysis.' },
  { icon: HistoryIcon, title: 'Session history', text: 'Completed analyses are listed for the current browser tab and can be cleared at any time.' },
];

export default function Home() {
  usePageTitle('');
  const { health, loading, error } = useHealth();

  return (
    <>
      <section className="relative overflow-hidden bg-gradient-to-b from-indigo-50 via-white to-white">
        <div aria-hidden="true" className="pointer-events-none absolute -top-24 left-1/2 h-72 w-[40rem] -translate-x-1/2 rounded-full bg-gradient-to-r from-indigo-200/50 to-violet-200/50 blur-3xl" />
        <div className="relative mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-24">
          <motion.div initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5 }} className="mx-auto max-w-3xl text-center">
            <p className="mx-auto inline-flex items-center gap-2 rounded-full border border-indigo-100 bg-white px-3 py-1 text-xs font-semibold text-indigo-700 shadow-sm">
              <Music className="h-3.5 w-3.5" aria-hidden="true" /> Music <span aria-hidden="true">·</span>
              <Video className="h-3.5 w-3.5" aria-hidden="true" /> Video <span aria-hidden="true">·</span> Deep Learning
            </p>
            <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-slate-900 sm:text-6xl">
              Every Beat Has a Secret. Every Scene Has a Story.
            </h1>
            <p className="mx-auto mt-5 max-w-2xl text-lg text-slate-600">
              Let every beat reveal its genre and every scene reveal its category. Discover a new way to understand music and video with GenreAI.
            </p>
            <div className="mt-8 flex flex-wrap justify-center gap-3">
              <Link to="/music" className="btn-primary">
                Analyze music <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link to="/video" className="btn-secondary">
                Analyze video
              </Link>
            </div>
          </motion.div>

          {/* Decorative only: this is NOT a prediction. */}
          <div aria-hidden="true" className="mx-auto mt-14 flex h-16 max-w-md items-center justify-center gap-1.5">
            {[0.35, 0.6, 0.85, 0.5, 1, 0.7, 0.4, 0.9, 0.55, 0.75, 0.3, 0.65, 0.45].map((h, i) => (
              <motion.span
                key={i}
                className="w-2 origin-center rounded-full bg-gradient-to-t from-indigo-500 to-violet-400"
                style={{ height: `${h * 100}%` }}
                animate={{ scaleY: [1, 0.55, 1] }}
                transition={{ duration: 2.2, repeat: Infinity, delay: i * 0.1, ease: 'easeInOut' }}
              />
            ))}
          </div>
        </div>
      </section>

      <section aria-labelledby="analyzers-heading" className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <h2 id="analyzers-heading" className="sr-only">
          Choose an analyzer
        </h2>
        <div className="grid gap-6 md:grid-cols-2">
          {[
            {
              kind: 'music' as const,
              to: '/music',
              icon: Music,
              title: 'Music Classification',
              text: 'Upload a song and get its genre predicted from the sound itself, using a spectrogram CNN.',
              meta: 'WAV · MP3 · FLAC',
            },
            {
              kind: 'video' as const,
              to: '/video',
              icon: Video,
              title: 'Video Classification',
              text: 'Upload a clip and the model labels it from sampled frames. It does not understand motion or audio.',
              meta: 'MP4 · MOV · AVI · WebM',
            },
          ].map((c, i) => (
            <motion.div key={c.kind} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4, delay: 0.1 + i * 0.1 }}>
              <Link to={c.to} className="card group block h-full p-6 transition hover:-translate-y-0.5 hover:border-indigo-300 hover:shadow-lg hover:shadow-indigo-100">
                <div className="flex items-start justify-between gap-3">
                  <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-600 to-violet-600 text-white">
                    <c.icon className="h-6 w-6" aria-hidden="true" />
                  </span>
                  <ReadinessBadge kind={c.kind} health={health} loading={loading} error={error} />
                </div>
                <h3 className="mt-5 text-xl font-bold text-slate-900">{c.title}</h3>
                <p className="mt-2 text-slate-600">{c.text}</p>
                <p className="mt-4 text-xs font-medium text-slate-500">{c.meta}</p>
                <span className="mt-5 inline-flex items-center gap-1.5 text-sm font-semibold text-indigo-700">
                  Open analyzer <ArrowRight className="h-4 w-4 transition group-hover:translate-x-1" aria-hidden="true" />
                </span>
              </Link>
            </motion.div>
          ))}
        </div>
      </section>

      <section aria-labelledby="how-heading" className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <h2 id="how-heading" className="text-center text-3xl font-bold tracking-tight text-slate-900">
          How it works
        </h2>
        <ol className="mt-8 grid gap-6 md:grid-cols-3">
          {STEPS.map((s, i) => (
            <li key={s.title} className="card p-6">
              <div className="flex items-center gap-3">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                  <s.icon className="h-5 w-5" aria-hidden="true" />
                </span>
                <span className="text-sm font-semibold text-violet-700">Step {i + 1}</span>
              </div>
              <h3 className="mt-4 text-lg font-bold text-slate-900">{s.title}</h3>
              <p className="mt-1.5 text-sm text-slate-600">{s.text}</p>
            </li>
          ))}
        </ol>
        <p className="mt-6 text-center text-sm">
          <Link to="/how-it-works" className="font-semibold text-indigo-700 hover:underline">
            Read the technical details <Clock className="ml-1 inline h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </p>
      </section>

      <section aria-labelledby="features-heading" className="mx-auto max-w-6xl px-4 pb-20 pt-12 sm:px-6">
        <h2 id="features-heading" className="text-center text-3xl font-bold tracking-tight text-slate-900">
          Built to be trustworthy
        </h2>
        <ul className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((f) => (
            <li key={f.title} className="card p-6">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-50 text-violet-600">
                <f.icon className="h-5 w-5" aria-hidden="true" />
              </span>
              <h3 className="mt-4 font-bold text-slate-900">{f.title}</h3>
              <p className="mt-1.5 text-sm text-slate-600">{f.text}</p>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
