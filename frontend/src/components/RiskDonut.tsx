import { PieChart, Pie, Cell, ResponsiveContainer, Legend, Tooltip } from 'recharts'
import { RISK_LABELS, riskColorVar } from '../lib/formatters'

interface RiskDonutProps {
  distribution: Record<string, number>
}

export function RiskDonut({ distribution }: RiskDonutProps) {
  const data = Object.entries(distribution).map(([level, count]) => ({
    name: RISK_LABELS[level] ?? level,
    value: count,
    color: riskColorVar(level),
  }))

  if (data.length === 0) {
    return <p className="text-sm text-[var(--color-mineral)] italic">Pas encore de données à afficher.</p>
  }

  return (
    <ResponsiveContainer width="100%" height={240}>
      <PieChart>
        <Pie data={data} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={2}>
          {data.map((entry) => (
            <Cell key={entry.name} fill={entry.color} stroke="var(--color-ivory)" strokeWidth={2} />
          ))}
        </Pie>
        <Tooltip
          contentStyle={{ fontFamily: 'IBM Plex Sans', fontSize: 12, borderRadius: 6, borderColor: 'var(--color-line)' }}
        />
        <Legend wrapperStyle={{ fontFamily: 'IBM Plex Sans', fontSize: 12 }} />
      </PieChart>
    </ResponsiveContainer>
  )
}
