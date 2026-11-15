import { Navigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isReady } = useAuth()
  // LOT 1 : la session est vérifiée auprès de l'API au chargement. Tant que la
  // réponse n'est pas arrivée, on n'affiche rien plutôt que de rediriger un
  // utilisateur pourtant connecté.
  if (!isReady) {
    return null
  }
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }
  return <>{children}</>
}
