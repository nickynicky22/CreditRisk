import { Link } from 'react-router-dom'
import { Illustration } from '../components/ui/Illustration'

export function NotFoundPage() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-[var(--color-ivory)] px-4 py-12">
      <div className="w-full max-w-lg rounded-sm border border-[var(--color-line)] bg-[var(--color-ivory-raised)] p-6 text-center shadow-sm sm:p-10">
        <Illustration
          name="erreur-404"
          alt="Illustration : page introuvable, erreur 404."
          className="mx-auto mb-6 w-full max-w-sm object-contain"
          loading="eager"
        />
        <h1 className="font-display text-2xl text-[var(--color-charcoal)] sm:text-3xl">Page introuvable</h1>
        <p className="mt-3 text-sm leading-relaxed text-[var(--color-mineral)]">
          L’adresse demandée n’existe pas ou n’est plus disponible. Revenez au tableau de bord
          pour continuer.
        </p>
        <Link
          to="/"
          className="mt-6 inline-flex min-h-10 items-center justify-center rounded-sm bg-[var(--color-charcoal)] px-5 py-2.5 text-sm font-medium text-[var(--color-ivory)]"
        >
          Retour à l’accueil
        </Link>
      </div>
    </main>
  )
}
