import { useId, type InputHTMLAttributes, type ReactNode } from 'react'

interface TextFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string
  error?: string
  hint?: ReactNode
}

/**
 * Champ de formulaire : libellé relié, aide et message d'erreur reliés par
 * aria-describedby, état invalide annoncé par aria-invalid.
 */
export function TextField({ label, error, hint, id, className = '', ...props }: TextFieldProps) {
  const autoId = useId()
  const fieldId = id ?? autoId
  const errorId = `${fieldId}-error`
  const hintId = `${fieldId}-hint`
  const describedBy = [error ? errorId : null, hint ? hintId : null].filter(Boolean).join(' ')

  return (
    <div>
      <label
        htmlFor={fieldId}
        className="mb-1 block text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)]"
      >
        {label}
      </label>
      <input
        id={fieldId}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy || undefined}
        className={`w-full rounded border bg-white px-3 py-2 text-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-charcoal)] ${
          error ? 'border-[var(--color-risk-tres-eleve)]' : 'border-[var(--color-line)]'
        } ${className}`}
        {...props}
      />
      {hint && (
        <p id={hintId} className="mt-1 text-xs text-[var(--color-mineral)]">
          {hint}
        </p>
      )}
      {error && (
        <p id={errorId} className="mt-1 text-xs" style={{ color: 'var(--color-risk-tres-eleve)' }}>
          {error}
        </p>
      )}
    </div>
  )
}
