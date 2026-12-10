import { Navigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isReady } = useAuth()
  // LOT 1 : la session est vérifiée auprès de l'API au chargement. Tant que la
  // réponse n'est pas arrivée, on affiche un état de chargement plutôt qu'une
  // page blanche ou une redirection d'un utilisateur pourtant connecté.
  if (!isReady) {
    return (
      <div role="status" aria-live="polite" className="flex min-h-screen items-center justify-center px-4">
        <p className="text-sm text-[var(--color-mineral)]">Vérification de la session...</p>
      </div>
    )
  }
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }
  return <>{children}</>
}
