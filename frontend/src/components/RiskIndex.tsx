import type { AffordabilityOut } from '../types'

interface RiskIndexProps {
  index: number
  statusLabel: string
  colorVar: string
  affordability: AffordabilityOut
  maxIndex?: number
}

interface RingDef {
  key: string
  label: string
  value: number // 0-100, normalisé (100 = favorable) — usage visuel uniquement
  display: string // ratio réel affiché, jamais un score
  radius: number
}

// Normalisation purement visuelle du profil d'endettement. Ce n'est ni une
// probabilité de défaut ni un score calibré : l'indice officiel vient des règles.
function buildRings(a: AffordabilityOut): RingDef[] {
  const dtiHealth = Math.max(0, Math.min(100, 100 * (1 - a.dti_ratio / 0.5)))
  const ptiHealth = Math.max(0, Math.min(100, 100 * (1 - a.pti_ratio / 0.4)))
  const ltiHealth = Math.max(0, Math.min(100, 100 * (1 - a.lti_ratio / 2.0)))
  const foirHealth = Math.max(0, Math.min(100, 100 * (1 - a.foir_ratio / 0.5)))

  return [
    { key: 'dti', label: "Taux d'endettement (DTI)", value: dtiHealth, display: `${(a.dti_ratio * 100).toFixed(1)} %`, radius: 34 },
    { key: 'pti', label: 'Mensualité / revenu (PTI)', value: ptiHealth, display: `${(a.pti_ratio * 100).toFixed(1)} %`, radius: 48 },
    { key: 'lti', label: 'Montant / revenu annuel (LTI)', value: ltiHealth, display: `${a.lti_ratio.toFixed(2)} ×`, radius: 62 },
    { key: 'foir', label: 'Charges fixes / revenu (FOIR)', value: foirHealth, display: `${(a.foir_ratio * 100).toFixed(1)} %`, radius: 76 },
  ]
}

const TICKS_PER_RING = 48
const TICK_LENGTH = 7
const CENTER = 110

function Ring({ def, colorVar }: { def: RingDef; colorVar: string }) {
  const activeCount = Math.round((def.value / 100) * TICKS_PER_RING)
  return (
    <g>
      {Array.from({ length: TICKS_PER_RING }).map((_, i) => {
        const angle = (i / TICKS_PER_RING) * 2 * Math.PI - Math.PI / 2
        const x1 = CENTER + def.radius * Math.cos(angle)
        const y1 = CENTER + def.radius * Math.sin(angle)
        const x2 = CENTER + (def.radius + TICK_LENGTH) * Math.cos(angle)
        const y2 = CENTER + (def.radius + TICK_LENGTH) * Math.sin(angle)
        const isActive = i < activeCount
        return (
          <line
            key={i} x1={x1} y1={y1} x2={x2} y2={y2}
            stroke={isActive ? colorVar : 'var(--color-mineral-light)'}
            strokeWidth={isActive ? 1.6 : 1} strokeLinecap="round"
            opacity={isActive ? 0.9 : 0.5}
          />
        )
      })}
    </g>
  )
}

export function RiskIndex({ index, statusLabel, colorVar, affordability, maxIndex = 850 }: RiskIndexProps) {
  const rings = buildRings(affordability)
  const clamped = Math.max(0, Math.min(maxIndex, index))

  return (
    <div className="flex flex-col items-center">
      <svg viewBox="0 0 220 220" className="w-64 h-64 dna-breathe">
        {rings.map((r) => <Ring key={r.key} def={r} colorVar={colorVar} />)}
        <text x={CENTER} y={CENTER - 4} textAnchor="middle" className="font-display"
              style={{ fontSize: '2.5rem', fontWeight: 600, fill: 'var(--color-charcoal)' }}>
          {clamped}
        </text>
        <text x={CENTER} y={CENTER + 16} textAnchor="middle" className="font-mono-num"
              style={{ fontSize: '0.6rem', fill: 'var(--color-mineral)' }}>
          / {maxIndex}
        </text>
        <text x={CENTER} y={CENTER + 32} textAnchor="middle" className="font-mono-num"
              style={{ fontSize: '0.65rem', letterSpacing: '0.12em', fill: colorVar, fontWeight: 500 }}>
          {statusLabel.toUpperCase()}
        </text>
      </svg>
      <p className="mt-1 text-[0.65rem] font-mono-num uppercase tracking-widest text-[var(--color-mineral)]">
        Indice de risque issu de règles
      </p>
      <p className="text-[0.65rem] text-center text-[var(--color-mineral)] max-w-xs">
        Ce n'est pas une probabilité de défaut calibrée. La décision reste humaine.
      </p>

      <ul className="mt-2 w-full max-w-xs space-y-1">
        {rings.map((r) => (
          <li key={r.key} className="flex items-center justify-between text-xs text-[var(--color-mineral)] font-mono-num">
            <span className="font-sans">{r.label}</span>
            <span>{r.display}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}
