import axios from 'axios'

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

// LOT 1 — la session est portée par un cookie HttpOnly posé par l'API : le
// navigateur l'envoie seul, aucun jeton ne transite ni ne réside côté JavaScript.
// `withCredentials` est indispensable pour que ce cookie soit transmis.
export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
})

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && window.location.pathname !== '/login') {
      // Plus rien à effacer côté stockage : le cookie est géré par le serveur.
      // Une session de démonstration expirée renvoie vers la connexion avec un
      // message dédié, pour proposer de relancer la démo.
      const detail = error.response?.data?.detail
      const demoExpired = typeof detail === 'string' && detail.toLowerCase().includes('démonstration')
      window.location.href = demoExpired ? '/login?demo=expired' : '/login'
    }
    return Promise.reject(error)
  }
)

export function extractErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      // Erreurs de validation Pydantic (422)
      return detail.map((d: { msg?: string }) => d.msg).join(' · ')
    }
    // Conflit structuré (409) : le serveur désigne la fiche existante.
    if (detail && typeof detail === 'object' && typeof (detail as { message?: string }).message === 'string') {
      return (detail as { message: string }).message
    }
    return error.message
  }
  return 'Une erreur inattendue est survenue'
}
