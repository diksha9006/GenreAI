import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import type { ClassScore } from '../types';
import { formatPercent, toPercent } from '../utils/format';

interface ProbabilityChartProps {
  /** Every class returned by the backend (probabilities are 0–1). */
  data: ClassScore[];
  /** Name of the winning class, drawn in the strong accent colour. */
  highlight?: string;
}

/**
 * Horizontal bar chart of the model's probability for each class.
 * Values are converted from fractions (0–1) to percentages here, for display only.
 * An accessible table with the same numbers is provided for screen readers.
 */
export function ProbabilityChart({ data, highlight }: ProbabilityChartProps) {
  const rows = data.map((d) => ({
    genre: d.genre,
    percent: Number(toPercent(d.probability).toFixed(2)),
    isTop: d.genre === highlight,
  }));

  if (rows.length === 0) {
    return <p className="text-sm text-slate-600">The backend returned no class probabilities.</p>;
  }

  return (
    <figure>
      <div role="img" aria-label="Bar chart of the probability for each class" style={{ height: Math.max(220, rows.length * 34) }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={rows} layout="vertical" margin={{ top: 4, right: 24, bottom: 4, left: 8 }}>
            <CartesianGrid horizontal={false} strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis type="number" domain={[0, 100]} tickFormatter={(v: number) => `${v}%`} stroke="#64748b" fontSize={12} />
            <YAxis type="category" dataKey="genre" width={110} stroke="#475569" fontSize={12} tickLine={false} />
            <Tooltip formatter={(value) => `${Number(value).toFixed(1)}%`} cursor={{ fill: '#eef2ff' }} />
            <Bar dataKey="percent" name="Probability" radius={[0, 6, 6, 0]} isAnimationActive={false}>
              {rows.map((r) => (
                <Cell key={r.genre} fill={r.isTop ? '#4f46e5' : '#c7d2fe'} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      <table className="sr-only">
        <caption>Probability for each class</caption>
        <thead>
          <tr>
            <th scope="col">Class</th>
            <th scope="col">Probability</th>
          </tr>
        </thead>
        <tbody>
          {data.map((d) => (
            <tr key={d.genre}>
              <th scope="row">{d.genre}</th>
              <td>{formatPercent(d.probability)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}
