import { useCallback, useEffect, useState } from 'react'
import { getDataQuality, getMonthlyState, monthlyExportUrl } from '../api/reporting'
import { extractErrorMessage } from '../api/client'

function formatValue(value: unknown): string {
  if (value === null || value === undefined) return '—'
  if (typeof value === 'object') return JSON.stringify(value, null, 2)
  return String(value)
}

function KeyValueTable({ title, payload }: { title: string; payload: unknown }) {
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
    return (
      <section>
        <h2 className="font-display text-lg mb-3">{title}</h2>
        <pre className="text-xs whitespace-pre-wrap break-words border border-[var(--color-line)] rounded-sm p-4 bg-white">{formatValue(payload)}</pre>
      </section>
    )
  }
  return (
    <section>
      <h2 className="font-display text-lg mb-3">{title}</h2>
      <div className="border border-[var(--color-line)] rounded-sm overflow-hidden">
        <table className="w-full text-sm">
          <tbody>
            {Object.entries(payload as Record<string, unknown>).map(([key, value]) => (
              <tr key={key} className="border-t border-[var(--color-line)] first:border-t-0 align-top">
                <th className="text-left font-mono-num text-xs uppercase tracking-wide text-[var(--color-mineral)] px-4 py-3 w-1/3">{key}</th>
                <td className="px-4 py-3 text-xs whitespace-pre-wrap break-words">{formatValue(value)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

export function ReportsPage() {
  const [month, setMonth] = useState(new Date().toISOString().slice(0, 7))
  const [quality, setQuality] = useState<unknown>(null)
  const [monthly, setMonthly] = useState<unknown>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = useCallback(() => {
    setLoading(true)
    setError(null)
    Promise.all([getDataQuality(), getMonthlyState(month)])
      .then(([qualityResult, monthlyResult]) => {
        setQuality(qualityResult)
        setMonthly(monthlyResult)
      })
      .catch((err) => setError(extractErrorMessage(err)))
      .finally(() => setLoading(false))
  }, [month])

  useEffect(() => { load() }, [load])

  return (
    <div className="px-10 py-12 max-w-5xl mx-auto">
      <div className="flex items-end justify-between gap-6 mb-2">
        <div>
          <h1 className="font-display text-2xl">Rapports</h1>
          <p className="text-sm text-[var(--color-mineral)] mt-1">Qualité des données et état mensuel. Les exports sont journalisés côté serveur.</p>
        </div>
      </div>

      <div className="flex items-end gap-3 my-6">
        <div>
          <label className="block text-xs uppercase tracking-wide text-[var(--color-mineral)] mb-1" htmlFor="report-month">Mois</label>
          <input id="report-month" type="month" value={month} onChange={(e) => setMonth(e.target.value)}
            className="border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm bg-white" />
        </div>
        <button type="button" onClick={load} disabled={loading}
          className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] px-4 py-2 rounded-sm text-sm font-medium disabled:opacity-40">
          {loading ? 'Chargement...' : 'Actualiser'}
        </button>
        <a href={monthlyExportUrl('xlsx', month)} className="border border-[var(--color-charcoal)] px-4 py-2 rounded-sm text-sm">Export Excel</a>
        <a href={monthlyExportUrl('pdf', month)} className="border border-[var(--color-charcoal)] px-4 py-2 rounded-sm text-sm">Export PDF</a>
      </div>

      {error && <p className="text-sm mb-6" style={{ color: 'var(--color-risk-tres-eleve)' }}>{error}</p>}

      {!loading && !error && (
        <div className="space-y-10">
          <KeyValueTable title={`État mensuel — ${month}`} payload={monthly} />
          <KeyValueTable title="Qualité des données" payload={quality} />
        </div>
      )}
    </div>
  )
}
