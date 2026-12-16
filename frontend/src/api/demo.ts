import { apiClient } from './client'
import type { DemoMode, Role } from '../types'

export interface DemoConfig {
  enabled: boolean
  inactivity_minutes: number
  absolute_minutes: number
  modes: DemoMode[]
}

export interface DemoSessionInfo {
  demo: boolean
  mode: DemoMode
  role: Role
  user: {
    id: string
    email: string
    full_name: string
    role: Role
    agency: string | null
  }
  expires_at: string
  absolute_expires_at: string
  inactivity_minutes: number
  message: string
}

export async function getDemoConfig(): Promise<DemoConfig> {
  const { data } = await apiClient.get<DemoConfig>('/demo/config')
  return data
}

export async function startDemo(mode: DemoMode = 'guest'): Promise<DemoSessionInfo> {
  const { data } = await apiClient.post<DemoSessionInfo>('/demo/session', null, {
    params: { mode },
  })
  return data
}

export async function getDemoSession(): Promise<DemoSessionInfo> {
  const { data } = await apiClient.get<DemoSessionInfo>('/demo/session')
  return data
}

export async function resetDemo(): Promise<DemoSessionInfo> {
  const { data } = await apiClient.post<DemoSessionInfo>('/demo/reset')
  return data
}

export async function exitDemo(): Promise<void> {
  await apiClient.delete('/demo/session')
}
