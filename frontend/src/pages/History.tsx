import { useState } from 'react';
import { Link } from 'react-router-dom';
import { FileAudio, FileVideo, History as HistoryIcon, Trash2 } from 'lucide-react';
import { usePageTitle } from '../hooks/usePageTitle';
import { clearHistory, loadHistory } from '../services/history';
import type { HistoryEntry } from '../types';
import { formatPercent } from '../utils/format';

function when(iso: string): string {
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? iso : date.toLocaleString();
}

export default function History() {
  usePageTitle('Session History');
  const [entries, setEntries] = useState<HistoryEntry[]>(() => loadHistory());
  const [confirming, setConfirming] = useState(false);

  function handleClear() {
    clearHistory();
    setEntries([]);
    setConfirming(false);
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 sm:py-14">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">Session History</h1>
          <p className="mt-3 max-w-xl text-slate-600">
            Analyses completed in this browser tab. History is stored only in your browser’s session storage and disappears when
            the tab is closed.
          </p>
        </div>
        {entries.length > 0 &&
          (confirming ? (
            <div className="flex items-center gap-2" role="group" aria-label="Confirm clearing history">
              <button type="button" className="btn-danger" onClick={handleClear}>
                <Trash2 className="h-4 w-4" aria-hidden="true" />
                Yes, clear all
              </button>
              <button type="button" className="btn-secondary" onClick={() => setConfirming(false)}>
                Cancel
              </button>
            </div>
          ) : (
            <button type="button" className="btn-danger" onClick={() => setConfirming(true)}>
              <Trash2 className="h-4 w-4" aria-hidden="true" />
              Clear history
            </button>
          ))}
      </div>

      {entries.length === 0 ? (
        <div className="card mt-8 flex flex-col items-center gap-3 px-6 py-14 text-center">
          <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600">
            <HistoryIcon className="h-7 w-7" aria-hidden="true" />
          </span>
          <h2 className="text-lg font-semibold text-slate-900">No analyses yet</h2>
          <p className="max-w-sm text-sm text-slate-600">Completed analyses will appear here. Analyze a file to get started.</p>
          <div className="mt-2 flex flex-wrap justify-center gap-3">
            <Link to="/music" className="btn-primary">
              Analyze music
            </Link>
            <Link to="/video" className="btn-secondary">
              Analyze video
            </Link>
          </div>
        </div>
      ) : (
        <div className="card mt-8 overflow-x-auto">
          <table className="w-full min-w-[40rem] text-left text-sm">
            <caption className="sr-only">Analyses completed in this session, newest first</caption>
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase tracking-wide text-slate-600">
              <tr>
                <th scope="col" className="px-4 py-3 font-semibold">File</th>
                <th scope="col" className="px-4 py-3 font-semibold">Type</th>
                <th scope="col" className="px-4 py-3 font-semibold">Predicted</th>
                <th scope="col" className="px-4 py-3 font-semibold">Confidence</th>
                <th scope="col" className="px-4 py-3 font-semibold">When</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {entries.map((e) => (
                <tr key={e.id}>
                  <th scope="row" className="max-w-[16rem] truncate px-4 py-3 font-medium text-slate-900" title={e.filename}>
                    {e.filename}
                  </th>
                  <td className="px-4 py-3 text-slate-700">
                    <span className="inline-flex items-center gap-1.5">
                      {e.mediaType === 'audio' ? (
                        <FileAudio className="h-4 w-4 text-indigo-600" aria-hidden="true" />
                      ) : (
                        <FileVideo className="h-4 w-4 text-violet-600" aria-hidden="true" />
                      )}
                      {e.mediaType === 'audio' ? 'Audio' : 'Video'}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-semibold text-indigo-700">{e.predictedGenre}</td>
                  <td className="px-4 py-3 tabular-nums text-slate-700">{formatPercent(e.confidence)}</td>
                  <td className="whitespace-nowrap px-4 py-3 text-slate-600">{when(e.timestamp)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
