import { apiClient } from './client'
import type { MfaEnrollOut, Token, User } from '../types'

export async function login(email: string, password: string): Promise<Token> {
  const form = new URLSearchParams()
  form.append('username', email)
  form.append('password', password)
  const { data } = await apiClient.post<Token>('/auth/login', form, {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
  })
  return data
}

export async function verifyMfa(challenge: string, code: string): Promise<Token> {
  const { data } = await apiClient.post<Token>('/auth/mfa/verify', { challenge, code })
  return data
}

export async function enrollMfa(challenge?: string): Promise<MfaEnrollOut> {
  const { data } = await apiClient.post<MfaEnrollOut>('/auth/mfa/enroll', { challenge })
  return data
}

export async function confirmMfa(challenge: string, code: string): Promise<Token> {
  const { data } = await apiClient.post<Token>('/auth/mfa/confirm', { challenge, code })
  return data
}

// LOT 1 — rehydratation de la session sans aucun stockage navigateur.
export async function me(): Promise<User> {
  const { data } = await apiClient.get<User>('/auth/me')
  return data
}

export async function updateProfile(full_name: string): Promise<User> {
  const { data } = await apiClient.patch<User>('/auth/me', { full_name })
  return data
}

export async function changePassword(
  current_password: string,
  new_password: string,
): Promise<{ status: string; revoked_sessions: number }> {
  const { data } = await apiClient.post('/auth/password', { current_password, new_password })
  return data
}

export async function logout(): Promise<void> {
  await apiClient.post('/auth/logout')
}

export async function register(email: string, password: string, full_name: string): Promise<User> {
  const { data } = await apiClient.post<User>('/auth/register', { email, password, full_name })
  return data
}
