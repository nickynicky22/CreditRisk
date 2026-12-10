import { useEffect, useState, type FormEvent } from 'react'
import { changePassword, me, updateProfile } from '../api/auth'
import { extractErrorMessage } from '../api/client'
import type { User } from '../types'
import { Alert } from '../components/ui/Alert'
import { Button } from '../components/ui/Button'

export function AccountPage() {
  const [profile, setProfile] = useState<User | null>(null)
  const [fullName, setFullName] = useState('')
  const [savingProfile, setSavingProfile] = useState(false)
  const [profileNotice, setProfileNotice] = useState<string | null>(null)

  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [savingPassword, setSavingPassword] = useState(false)
  const [passwordNotice, setPasswordNotice] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    me()
      .then((user) => {
        setProfile(user)
        setFullName(user.full_name)
      })
      .catch((err) => setError(extractErrorMessage(err)))
  }, [])

  async function handleProfile(e: FormEvent) {
    e.preventDefault()
    setSavingProfile(true)
    setError(null)
    setProfileNotice(null)
    try {
      const updated = await updateProfile(fullName.trim())
      setProfile(updated)
      setFullName(updated.full_name)
      setProfileNotice('Nom affiché enregistré.')
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setSavingProfile(false)
    }
  }

  async function handlePassword(e: FormEvent) {
    e.preventDefault()
    setError(null)
    setPasswordNotice(null)
    if (newPassword !== confirmPassword) {
      setError('Les deux nouveaux mots de passe ne sont pas identiques.')
      return
    }
    setSavingPassword(true)
    try {
      const result = await changePassword(currentPassword, newPassword)
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
      setPasswordNotice(
        `Mot de passe changé. ${result.revoked_sessions} autre(s) session(s) révoquée(s).`,
      )
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setSavingPassword(false)
    }
  }

  const inputClass = 'w-full border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm bg-white'
  const labelClass = 'block text-xs uppercase tracking-wide text-[var(--color-mineral)] mb-1'

  return (
    <div className="mx-auto max-w-2xl px-4 py-8 sm:px-6 md:px-10 md:py-12">
      <h1 className="font-display text-2xl mb-2">Mon compte</h1>
      <p className="text-sm text-[var(--color-mineral)] mb-6">
        {profile ? `${profile.email} · rôle ${profile.role}${profile.agency ? ` · agence ${profile.agency}` : ''}` : 'Chargement...'}
      </p>

      {error && <Alert>{error}</Alert>}

      <form onSubmit={handleProfile} className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6 mb-8">
        <h2 className="font-display text-lg mb-4">Profil</h2>
        <label className={labelClass} htmlFor="account-name">Nom affiché</label>
        <input id="account-name" required minLength={2} value={fullName}
          onChange={(e) => setFullName(e.target.value)} className={inputClass} />
        {profileNotice && <Alert variant="success" className="mt-4">{profileNotice}</Alert>}
        <Button type="submit" className="mt-4" disabled={savingProfile}>
          {savingProfile ? 'Enregistrement...' : 'Enregistrer'}
        </Button>
      </form>

      <form onSubmit={handlePassword} className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
        <h2 className="font-display text-lg mb-4">Mot de passe</h2>
        <div className="grid grid-cols-1 gap-4">
          <div>
            <label className={labelClass} htmlFor="current-password">Mot de passe actuel</label>
            <input id="current-password" type="password" required autoComplete="current-password"
              value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} className={inputClass} />
          </div>
          <div>
            <label className={labelClass} htmlFor="new-password">Nouveau mot de passe</label>
            <input id="new-password" type="password" required minLength={12} autoComplete="new-password"
              value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className={inputClass} />
            <p className="text-[11px] text-[var(--color-mineral)] mt-1">12 caractères minimum.</p>
          </div>
          <div>
            <label className={labelClass} htmlFor="confirm-password">Confirmer le nouveau mot de passe</label>
            <input id="confirm-password" type="password" required minLength={12} autoComplete="new-password"
              value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} className={inputClass} />
          </div>
        </div>
        {passwordNotice && <Alert variant="success" className="mt-4">{passwordNotice}</Alert>}
        <Button type="submit" className="mt-4" disabled={savingPassword}>
          {savingPassword ? 'Changement...' : 'Changer le mot de passe'}
        </Button>
      </form>
    </div>
  )
}
