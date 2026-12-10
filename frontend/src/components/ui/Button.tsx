import type { ButtonHTMLAttributes } from 'react'

type Variant = 'primary' | 'secondary' | 'ghost'

const VARIANTS: Record<Variant, string> = {
  primary:
    'bg-[var(--color-charcoal)] text-[var(--color-ivory)] border border-transparent hover:opacity-90',
  secondary:
    'border border-[var(--color-charcoal)] text-[var(--color-charcoal)] bg-transparent hover:bg-[var(--color-ivory)]',
  ghost:
    'border border-transparent text-[var(--color-mineral)] underline underline-offset-2 hover:text-[var(--color-charcoal)]',
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant
}

/** Bouton commun : mêmes cibles tactiles et mêmes états sur toutes les pages. */
export function Button({ variant = 'primary', className = '', type = 'button', ...props }: ButtonProps) {
  return (
    <button
      type={type}
      className={`inline-flex min-h-9 items-center justify-center gap-2 rounded-sm px-4 py-2 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-charcoal)] focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-40 ${VARIANTS[variant]} ${className}`}
      {...props}
    />
  )
}
