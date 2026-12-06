import { apiClient } from './client'

export interface Derogation {
  id: string
  rule_code: string
  status: string
  reason: string
  dti_before_percent: number
  dti_after_percent: number
  cap_percent: number
}

export interface DerogationCreateInput {
  loan_application_id: string
  rule_code: string
  reason: string
  dti_after_percent: number
}

export async function listDerogations(applicationId: string): Promise<Derogation[]> {
  const { data } = await apiClient.get<{ derogations: Derogation[] }>(`/lot2c/derogations/${applicationId}`)
  return data.derogations
}

export async function createDerogation(payload: DerogationCreateInput): Promise<void> {
  await apiClient.post('/lot2c/derogations', payload)
}

export async function approveDerogation(derogationId: string, decisionReason?: string): Promise<void> {
  await apiClient.post(`/lot2c/derogations/${derogationId}/approve`, {
    decision_reason: decisionReason || null,
  })
}
