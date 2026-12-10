import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { confirmMfa, enrollMfa } from '../api/auth'
import { extractErrorMessage } from '../api/client'
import { Alert } from '../components/ui/Alert'
import { Button } from '../components/ui/Button'
import { TextField } from '../components/ui/TextField'

export function LoginPage() {
  const { login, verifyMfa } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [challenge, setChallenge] = useState<string | null>(null)
  const [mfaCode, setMfaCode] = useState('')
  const [enroll, setEnroll] = useState<{ uri: string; secret: string } | null>(null)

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

  return (
    <main className="flex min-h-screen items-center justify-center bg-[var(--color-charcoal)] px-4 py-10">
      <div className="w-full max-w-sm rounded-sm bg-[var(--color-ivory-raised)] p-6 shadow-xl sm:p-8">
        <h1 className="font-display text-2xl text-[var(--color-charcoal)] text-center">CreditRisk AI</h1>
        <p className="text-xs text-center text-[var(--color-mineral)] mt-1 mb-6 tracking-wide uppercase">
          {challenge ? 'Double authentification' : 'Accès analyste'}
        </p>

        {!challenge ? (
          <form onSubmit={handleSubmit} className="space-y-4">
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
            {error && <Alert>{error}</Alert>}
            <Button type="submit" disabled={loading} className="w-full py-2.5">
              {loading ? 'Connexion...' : 'Se connecter'}
            </Button>
          </form>
        ) : (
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
        )}
      </div>
    </main>
  )
}
