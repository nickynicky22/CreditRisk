import type { ReactNode } from 'react'

/**
 * Cadre de tableau : le tableau défile horizontalement sur petit écran au lieu
 * de déborder de la page. Le libellé sert de légende pour les lecteurs d'écran.
 */
export function TableShell({
  children,
  label,
  minWidth = '40rem',
}: {
  children: ReactNode
  label: string
  minWidth?: string
}) {
  return (
    <div className="overflow-hidden rounded-sm border border-[var(--color-line)] bg-[var(--color-ivory-raised)]">
      <div className="overflow-x-auto">
        <table className="w-full text-sm" style={{ minWidth }}>
          <caption className="sr-only">{label}</caption>
          {children}
        </table>
      </div>
    </div>
  )
}
