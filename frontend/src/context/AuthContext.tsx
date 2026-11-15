import { createContext, useContext, useState, useCallback, useEffect, type ReactNode } from 'react'
import type { Role } from '../types'
import { login as apiLogin, logout as apiLogout, me as apiMe, verifyMfa as apiVerifyMfa } from '../api/auth'

interface LoginResult {
  mfaRequired: boolean
  challenge?: string | null
  message?: string | null
}

interface AuthContextValue {
  role: Role | null
  isAuthenticated: boolean
  /** false tant que la session n'a pas été vérifiée auprès de l'API. */
  isReady: boolean
  canWrite: boolean
  isAdmin: boolean
  isCommittee: boolean
  /** LOT 1.B/3C — superviseur, direction PME ou comité. */
  isDecisionMaker: boolean
  login: (email: string, password: string) => Promise<LoginResult>
  verifyMfa: (challenge: string, code: string) => Promise<void>
  logout: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

/**
 * LOT 1 — la session ne vit plus dans le navigateur.
 *
 * Le jeton est déposé par l'API dans un cookie HttpOnly, inaccessible au
 * JavaScript. Au chargement, le rôle est récupéré auprès de `/auth/me` : rien
 * n'est lu dans `localStorage`, donc un script injecté ne peut ni lire ni forger
 * une session.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [role, setRole] = useState<Role | null>(null)
  const [isReady, setIsReady] = useState(false)

  useEffect(() => {
    let cancelled = false
    apiMe()
      .then((user) => {
        if (!cancelled) setRole(user.role)
      })
      .catch(() => {
        if (!cancelled) setRole(null)
      })
      .finally(() => {
        if (!cancelled) setIsReady(true)
      })
    return () => {
      cancelled = true
    }
  }, [])

  const login = useCallback(async (email: string, password: string): Promise<LoginResult> => {
    const result = await apiLogin(email, password)
    if (result.mfa_required && result.mfa_challenge) {
      return { mfaRequired: true, challenge: result.mfa_challenge, message: result.message }
    }
    setRole(result.role)
    return { mfaRequired: false }
  }, [])

  const verifyMfa = useCallback(async (challenge: string, code: string) => {
    const result = await apiVerifyMfa(challenge, code)
    setRole(result.role)
  }, [])

  const logout = useCallback(async () => {
    try {
      await apiLogout()
    } catch {
      // Le cookie est de toute façon effacé à la prochaine connexion : on ne bloque
      // pas la déconnexion sur une erreur réseau.
    }
    setRole(null)
  }, [])

  const value: AuthContextValue = {
    role,
    isAuthenticated: !!role,
    isReady,
    // LOT 1.A — l'administrateur ne saisit plus de dossier : la saisie est
    // réservée aux chargés de clientèle.
    canWrite: role === 'analyst',
    isAdmin: role === 'admin',
    isCommittee: role === 'credit_committee',
    // LOT 1.B/3C — le superviseur tranche les dossiers de son agence, la
    // direction PME et le comité ont une compétence transversale. Le plafond
    // exact reste contrôlé par l'API via delegation_rules.
    isDecisionMaker:
      role === 'supervisor' || role === 'pme_director' || role === 'credit_committee',
    login,
    verifyMfa,
    logout,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth doit être utilisé à l\'intérieur de <AuthProvider>')
  return ctx
}
