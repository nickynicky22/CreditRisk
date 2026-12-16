import { useEffect, useState, type FormEvent } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { confirmMfa, enrollMfa } from '../api/auth'
import { getDemoConfig } from '../api/demo'
import { extractErrorMessage } from '../api/client'
import { Alert } from '../components/ui/Alert'
import { Button } from '../components/ui/Button'
import { TextField } from '../components/ui/TextField'

export function LoginPage() {
  const { login, verifyMfa, startDemo } = useAuth()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const demoExpired = searchParams.get('demo') === 'expired'
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [demoLoading, setDemoLoading] = useState<'account' | 'guest' | null>(null)
  const [demoEnabled, setDemoEnabled] = useState(true)
  const [challenge, setChallenge] = useState<string | null>(null)
  const [mfaCode, setMfaCode] = useState('')
  const [enroll, setEnroll] = useState<{ uri: string; secret: string } | null>(null)

  useEffect(() => {
    let cancelled = false
    getDemoConfig()
      .then((config) => {
        if (!cancelled) setDemoEnabled(config.enabled)
      })
      .catch(() => {
        // Configuration indisponible : les boutons restent affichés et l'API tranchera.
      })
    return () => {
      cancelled = true
    }
  }, [])

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const result = await login(email, password)
      if (result.mfaRequired && result.challenge) {
        setChallenge(result.challenge)
      } else {
        navigate('/')
      }
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  async function handleDemo(mode: 'account' | 'guest') {
    setError(null)
    setDemoLoading(mode)
    try {
      await startDemo(mode)
      navigate('/')
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setDemoLoading(null)
    }
  }

  const busy = loading || demoLoading !== null

  async function handleMfa(e: FormEvent) {
    e.preventDefault()
    if (!challenge) return
    setError(null)
    setLoading(true)
    try {
      if (enroll) {
        await confirmMfa(challenge, mfaCode)
      } else {
        await verifyMfa(challenge, mfaCode)
      }
      navigate('/')
    } catch (err) {
      const msg = extractErrorMessage(err)
      setError(msg)
      if (String(msg).toLowerCase().includes('enrôlement') || String(msg).toLowerCase().includes('active')) {
        try {
          const data = await enrollMfa(challenge)
          setEnroll({ uri: data.provisioning_uri, secret: data.secret })
          setError('Scannez la clé dans votre application TOTP, puis saisissez le code de confirmation.')
        } catch (enrollErr) {
          setError(extractErrorMessage(enrollErr))
        }
      }
    } finally {
      setLoading(false)
    }
  }

  async function startEnroll() {
    if (!challenge) return
    setError(null)
    try {
      const data = await enrollMfa(challenge)
      setEnroll({ uri: data.provisioning_uri, secret: data.secret })
    } catch (err) {
      setError(extractErrorMessage(err))
    }
  }

  if (challenge) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[var(--color-charcoal)] px-4 py-10">
        <div className="w-full max-w-sm rounded-sm bg-[var(--color-ivory-raised)] p-6 shadow-xl sm:p-8">
          <h1 className="font-display text-2xl text-[var(--color-charcoal)] text-center">CreditRisk AI</h1>
          <p className="text-xs text-center text-[var(--color-mineral)] mt-1 mb-6 tracking-wide uppercase">
            Double authentification
          </p>
          <form onSubmit={handleMfa} className="space-y-4">
            <p className="text-sm text-[var(--color-mineral)]">
              Saisissez le code à 6 chiffres de votre application d'authentification.
            </p>
            {enroll && (
              <div className="text-xs break-all bg-white border border-[var(--color-line)] rounded p-2">
                <div><strong>Secret :</strong> {enroll.secret}</div>
                <div className="mt-1"><strong>URI :</strong> {enroll.uri}</div>
              </div>
            )}
            <TextField
              id="mfa"
              label="Code TOTP"
              inputMode="numeric"
              autoComplete="one-time-code"
              pattern="[0-9]*"
              required
              value={mfaCode}
              onChange={(e) => setMfaCode(e.target.value)}
              hint="Six chiffres, sans espace."
            />
            {error && <Alert>{error}</Alert>}
            {!enroll && (
              <Button variant="ghost" onClick={startEnroll} className="w-full">
                Enrôler un dispositif
              </Button>
            )}
            <Button type="submit" disabled={loading} className="w-full py-2.5">
              {loading ? 'Vérification...' : enroll ? 'Confirmer l’enrôlement' : 'Vérifier'}
            </Button>
          </form>
        </div>
      </main>
    )
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-[var(--color-charcoal)] px-4 py-10">
      <div className="w-full max-w-4xl rounded-sm bg-[var(--color-ivory-raised)] p-6 shadow-xl sm:p-8">
        <div className="text-center">
          <h1 className="font-display text-2xl text-[var(--color-charcoal)]">CreditRisk AI</h1>
          <p className="text-xs text-center text-[var(--color-mineral)] mt-1 tracking-wide uppercase">
            Analyse de risque de crédit
          </p>
        </div>

        {demoExpired && (
          <div className="mt-5">
            <Alert variant="info">
              Votre session de démonstration a expiré. Vous pouvez relancer la démonstration ci-dessous.
            </Alert>
          </div>
        )}

        <section aria-labelledby="decouvrir-titre" className="mt-6">
          <div className="flex items-center gap-3" aria-hidden="true">
            <span className="h-px flex-1 bg-[var(--color-line)]" />
            <span className="annotation-tag">Découvrez notre application</span>
            <span className="h-px flex-1 bg-[var(--color-line)]" />
          </div>
          <h2 id="decouvrir-titre" className="mt-4 text-center font-display text-lg text-[var(--color-charcoal)]">
            Trois façons d’accéder à CreditRisk AI
          </h2>
          <p className="mt-1 text-center text-xs text-[var(--color-mineral)]">
            Les deux modes de démonstration utilisent uniquement des données fictives et isolées.
          </p>

          {error && <div className="mt-4"><Alert>{error}</Alert></div>}

          <div className="mt-6 grid gap-4 md:grid-cols-3">
            {/* OPTION A — connexion classique */}
            <div className="flex flex-col rounded-sm border border-[var(--color-line)] bg-[var(--color-ivory)] p-5 transition-colors hover:border-[var(--color-charcoal)]">
              <p className="font-mono-num text-[0.65rem] font-semibold uppercase tracking-[0.16em] text-[var(--color-mineral)]">
                Option A
              </p>
              <h3 className="mt-1 font-display text-base text-[var(--color-charcoal)]">Connexion classique</h3>
              <p className="mt-1 mb-4 text-xs leading-relaxed text-[var(--color-mineral)]">
                Pour les utilisateurs qui possèdent déjà un compte.
              </p>
              <form onSubmit={handleSubmit} className="mt-auto space-y-3">
                <TextField
                  id="email"
                  label="Email"
                  type="email"
                  autoComplete="username"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
                <TextField
                  id="password"
                  label="Mot de passe"
                  type="password"
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                <Button type="submit" disabled={busy} className="w-full py-2.5">
                  {loading ? 'Connexion...' : 'Se connecter'}
                </Button>
              </form>
            </div>

            {/* OPTION B — accès rapide avec compte démo */}
            <div className="flex flex-col rounded-sm border-2 border-[var(--color-terracotta)] bg-[var(--color-ivory)] p-5 shadow-sm">
              <p className="font-mono-num text-[0.65rem] font-semibold uppercase tracking-[0.16em] text-[var(--color-terracotta)]">
                Option B
              </p>
              <h3 className="mt-1 font-display text-base text-[var(--color-charcoal)]">Accès rapide à la démo</h3>
              <p className="mt-1 text-xs leading-relaxed text-[var(--color-mineral)]">
                Pour découvrir l’application en quelques secondes avec un compte de démonstration préconfiguré.
              </p>
              <ul className="mt-3 space-y-1 text-xs text-[var(--color-mineral)]">
                <li>· Aucun email, aucun mot de passe</li>
                <li>· Données fictives réalistes</li>
                <li>· Tableau de bord immédiat</li>
              </ul>
              <div className="mt-auto pt-4">
                <Button
                  type="button"
                  disabled={busy || !demoEnabled}
                  onClick={() => handleDemo('account')}
                  className="w-full py-2.5"
                >
                  {demoLoading === 'account' ? 'Préparation de la démo...' : 'Accès rapide à la démo'}
                </Button>
                {!demoEnabled && (
                  <p className="mt-2 text-[0.7rem] text-[var(--color-mineral)]">
                    La démonstration est momentanément désactivée.
                  </p>
                )}
              </div>
            </div>

            {/* OPTION C — mode démo libre */}
            <div className="flex flex-col rounded-sm border border-[var(--color-line)] bg-[var(--color-ivory)] p-5 transition-colors hover:border-[var(--color-charcoal)]">
              <p className="font-mono-num text-[0.65rem] font-semibold uppercase tracking-[0.16em] text-[var(--color-mineral)]">
                Option C
              </p>
              <h3 className="mt-1 font-display text-base text-[var(--color-charcoal)]">Mode démo libre</h3>
              <p className="mt-1 text-xs leading-relaxed text-[var(--color-mineral)]">
                Pour tester l’application sans aucun compte, avec une session temporaire et sécurisée.
              </p>
              <ul className="mt-3 space-y-1 text-xs text-[var(--color-mineral)]">
                <li>· Aucune information personnelle</li>
                <li>· Formulaires et pages testables</li>
                <li>· Modifications temporaires</li>
              </ul>
              <div className="mt-auto pt-4">
                <Button
                  type="button"
                  variant="secondary"
                  disabled={busy || !demoEnabled}
                  onClick={() => handleDemo('guest')}
                  className="w-full py-2.5"
                >
                  {demoLoading === 'guest' ? 'Initialisation...' : 'Tester sans compte'}
                </Button>
              </div>
            </div>
          </div>
        </section>
      </div>
    </main>
  )
}
