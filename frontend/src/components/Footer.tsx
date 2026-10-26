import { Link } from 'react-router-dom';
import { Brand } from './Navbar';

export function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-white">
      <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 sm:px-6 md:grid-cols-[2fr_1fr_1fr]">
        <div className="space-y-3">
          <Brand />
          <p className="max-w-md text-sm text-slate-600">
            GenreAI is a college Deep Learning project. Predictions come only from models trained on your own machine; nothing
            is simulated.
          </p>
        </div>
        <nav aria-label="Analyzers" className="space-y-2 text-sm">
          <p className="font-semibold text-slate-900">Analyze</p>
          <ul className="space-y-1.5 text-slate-600">
            <li>
              <Link className="hover:text-indigo-700" to="/music">
                Music classification
              </Link>
            </li>
            <li>
              <Link className="hover:text-indigo-700" to="/video">
                Video classification
              </Link>
            </li>
          </ul>
        </nav>
        <nav aria-label="More" className="space-y-2 text-sm">
          <p className="font-semibold text-slate-900">Learn more</p>
          <ul className="space-y-1.5 text-slate-600">
            <li>
              <Link className="hover:text-indigo-700" to="/how-it-works">
                How it works
              </Link>
            </li>
            <li>
              <Link className="hover:text-indigo-700" to="/history">
                Session history
              </Link>
            </li>
          </ul>
        </nav>
      </div>
      <div className="border-t border-slate-100 py-4 text-center text-xs text-slate-500">
        © {new Date().getFullYear()} GenreAI · Built with React, TypeScript and a FastAPI backend
      </div>
    </footer>
  );
}
