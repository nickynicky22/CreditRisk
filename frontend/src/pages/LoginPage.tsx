import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { confirmMfa, enrollMfa } from '../api/auth'
import { extractErrorMessage } from '../api/client'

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
        } catch { /* ignore */ }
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
    <div className="min-h-screen flex items-center justify-center bg-[var(--color-charcoal)] px-4">
      <div className="w-full max-w-sm bg-[var(--color-ivory-raised)] rounded-sm shadow-xl p-8">
        <p className="font-display text-2xl text-[var(--color-charcoal)] text-center">CreditRisk AI</p>
        <p className="text-xs text-center text-[var(--color-mineral)] mt-1 mb-6 tracking-wide uppercase">
          {challenge ? 'Double authentification' : 'Accès analyste'}
        </p>

        {!challenge ? (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1" htmlFor="email">Email</label>
              <input id="email" type="email" required value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full border border-[var(--color-line)] rounded px-3 py-2 bg-white focus:outline-none focus:ring-2 focus:ring-[var(--color-charcoal)]" />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1" htmlFor="password">Mot de passe</label>
              <input id="password" type="password" required value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full border border-[var(--color-line)] rounded px-3 py-2 bg-white focus:outline-none focus:ring-2 focus:ring-[var(--color-charcoal)]" />
            </div>
            {error && <p className="text-sm text-[var(--color-risk-tres-eleve)] bg-red-50 border border-red-200 rounded px-3 py-2">{error}</p>}
            <button type="submit" disabled={loading}
              className="w-full bg-[var(--color-charcoal)] text-white rounded py-2 font-medium hover:bg-[var(--color-mineral)] transition-colors disabled:opacity-50">
              {loading ? 'Connexion...' : 'Se connecter'}
            </button>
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
            <div>
              <label className="block text-sm font-medium mb-1" htmlFor="mfa">Code TOTP</label>
              <input id="mfa" inputMode="numeric" pattern="[0-9]*" required value={mfaCode}
                onChange={(e) => setMfaCode(e.target.value)}
                className="w-full border border-[var(--color-line)] rounded px-3 py-2 bg-white focus:outline-none focus:ring-2 focus:ring-[var(--color-charcoal)]" />
            </div>
            {error && <p className="text-sm text-[var(--color-risk-tres-eleve)] bg-red-50 border border-red-200 rounded px-3 py-2">{error}</p>}
            {!enroll && (
              <button type="button" onClick={startEnroll} className="w-full text-sm underline text-[var(--color-mineral)]">
                Enrôler un dispositif
              </button>
            )}
            <button type="submit" disabled={loading}
              className="w-full bg-[var(--color-charcoal)] text-white rounded py-2 font-medium hover:bg-[var(--color-mineral)] transition-colors disabled:opacity-50">
              {loading ? 'Vérification...' : enroll ? 'Confirmer l’enrôlement' : 'Vérifier'}
            </button>
          </form>
        )}
      </div>
    </div>
  )
}
