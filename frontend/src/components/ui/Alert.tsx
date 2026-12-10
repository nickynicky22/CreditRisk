import type { ReactNode } from 'react'

type Variant = 'error' | 'success' | 'info'

const STYLES: Record<Variant, { color: string; stamp: string }> = {
  error: { color: 'var(--color-risk-tres-eleve)', stamp: 'Erreur' },
  success: { color: 'var(--color-trust-green)', stamp: 'OK' },
  info: { color: 'var(--color-mineral)', stamp: 'Info' },
}

/**
 * Message d'état. Une erreur est annoncée immédiatement par les lecteurs
 * d'écran (role="alert"), un succès ou une information poliment.
 */
export function Alert({
  children,
  variant = 'error',
  className = '',
}: {
  children: ReactNode
  variant?: Variant
  className?: string
}) {
  const { color, stamp } = STYLES[variant]
  return (
    <div
      role={variant === 'error' ? 'alert' : 'status'}
      aria-live={variant === 'error' ? 'assertive' : 'polite'}
      className={`mb-4 flex items-start gap-3 border-l-2 px-4 py-2 text-sm ${className}`}
      style={{ borderColor: color, color }}
    >
      <span aria-hidden="true" className="font-mono-num text-[0.7rem] uppercase tracking-wide">
        {stamp}
      </span>
      <span className="min-w-0 break-words">{children}</span>
    </div>
  )
}
