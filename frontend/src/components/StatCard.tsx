interface StatCardProps {
  label: string
  value: string
  sublabel?: string
}

export function StatCard({ label, value, sublabel }: StatCardProps) {
  return (
    <div className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm px-5 py-4">
      <p className="text-xs uppercase tracking-wide text-[var(--color-mineral)]">{label}</p>
      <p className="font-mono-num text-3xl mt-1 text-[var(--color-charcoal)]">{value}</p>
      {sublabel && <p className="text-xs text-[var(--color-mineral)] mt-1">{sublabel}</p>}
    </div>
  )
}
