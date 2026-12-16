import { createContext, useContext, useState, useCallback, useEffect, type ReactNode } from 'react'
import type { DemoMode, Role } from '../types'
import { login as apiLogin, logout as apiLogout, me as apiMe, verifyMfa as apiVerifyMfa } from '../api/auth'
import {
  exitDemo as apiExitDemo,
  resetDemo as apiResetDemo,
  startDemo as apiStartDemo,
} from '../api/demo'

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
  /** Vrai pendant toute la session de démonstration (badge et restrictions UI). */
  isDemo: boolean
  /** 'account' = compte de démonstration ; 'guest' = mode démo libre. */
  demoMode: DemoMode | null
  demoExpiresAt: string | null
  canWrite: boolean
  isAdmin: boolean
  isCommittee: boolean
  /** LOT 1.B/3C — superviseur, direction PME ou comité. */
  isDecisionMaker: boolean
  login: (email: string, password: string) => Promise<LoginResult>
  verifyMfa: (challenge: string, code: string) => Promise<void>
  startDemo: (mode?: DemoMode) => Promise<void>
  resetDemo: () => Promise<string>
  exitDemo: () => Promise<void>
  logout: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

/**
 * LOT 1 — la session ne vit plus dans le navigateur.
 *
 * Le jeton est déposé par l'API dans un cookie HttpOnly, inaccessible au
 * JavaScript. Au chargement, le rôle est récupéré auprès de `/auth/me` : rien
 * n'est lu dans `localStorage`, donc un script injecté ne peut ni lire ni forger
 * une session. Le mode démonstration suit le même principe : un cookie HttpOnly
 * distinct, validé côté serveur, et un drapeau `is_demo` renvoyé par l'API.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [role, setRole] = useState<Role | null>(null)
  const [isDemo, setIsDemo] = useState(false)
  const [demoMode, setDemoMode] = useState<DemoMode | null>(null)
  const [demoExpiresAt, setDemoExpiresAt] = useState<string | null>(null)
  const [isReady, setIsReady] = useState(false)

  useEffect(() => {
    let cancelled = false
    apiMe()
      .then((user) => {
        if (cancelled) return
        setRole(user.role)
        setIsDemo(!!user.is_demo)
        setDemoMode(user.is_demo ? (user.demo_mode ?? 'guest') : null)
        setDemoExpiresAt(user.demo_expires_at ?? null)
      })
      .catch(() => {
        if (cancelled) return
        setRole(null)
        setIsDemo(false)
        setDemoMode(null)
        setDemoExpiresAt(null)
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
    setIsDemo(false)
    setDemoMode(null)
    setDemoExpiresAt(null)
    setRole(result.role)
    return { mfaRequired: false }
  }, [])

  const verifyMfa = useCallback(async (challenge: string, code: string) => {
    const result = await apiVerifyMfa(challenge, code)
    setIsDemo(false)
    setDemoMode(null)
    setDemoExpiresAt(null)
    setRole(result.role)
  }, [])

  const startDemo = useCallback(async (mode: DemoMode = 'guest') => {
    const info = await apiStartDemo(mode)
    setRole(info.role)
    setIsDemo(true)
    setDemoMode(info.mode)
    setDemoExpiresAt(info.expires_at)
  }, [])

  const resetDemo = useCallback(async (): Promise<string> => {
    const info = await apiResetDemo()
    setRole(info.role)
    setIsDemo(true)
    setDemoMode(info.mode)
    setDemoExpiresAt(info.expires_at)
    return info.message
  }, [])

  const exitDemo = useCallback(async () => {
    try {
      await apiExitDemo()
    } catch {
      // Le cookie expirera de toute façon côté navigateur : on ne bloque pas la sortie.
    }
    setRole(null)
    setIsDemo(false)
    setDemoMode(null)
    setDemoExpiresAt(null)
  }, [])

  const logout = useCallback(async () => {
    if (isDemo) {
      await exitDemo()
      return
    }
    try {
      await apiLogout()
    } catch {
      // Le cookie est de toute façon effacé à la prochaine connexion : on ne bloque
      // pas la déconnexion sur une erreur réseau.
    }
    setRole(null)
    setIsDemo(false)
    setDemoMode(null)
    setDemoExpiresAt(null)
  }, [exitDemo, isDemo])

  const value: AuthContextValue = {
    role,
    isAuthenticated: !!role,
    isReady,
    isDemo,
    demoMode,
    demoExpiresAt,
    // LOT 1.A — l'administrateur ne saisit plus de dossier : la saisie est
    // réservée aux chargés de clientèle. Le compte fictif de démo est analyst.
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
    startDemo,
    resetDemo,
    exitDemo,
    logout,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth doit être utilisé à l\'intérieur de <AuthProvider>')
  return ctx
}
