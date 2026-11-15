import { apiClient, API_BASE_URL } from './client'
import { readPage, type Paged } from './pagination'
import type {
  LoanType, LoanApplicationCreate, DecisionEngineResult, CommitteeDecisionIn,
  LoanApplicationListItem, BusinessAnalysis, LoanHistory, AiLoanSummary,
} from '../types'

export async function listLoanTypes(): Promise<LoanType[]> {
  const { data } = await apiClient.get<LoanType[]>('/loan-types')
  return data
}

export interface LoanListFilters {
  status?: string
  clientType?: string
  q?: string
}

export async function listLoanApplications(
  filters: LoanListFilters = {},
  page = 1,
  pageSize = 20,
): Promise<Paged<LoanApplicationListItem>> {
  const params: Record<string, string | number> = { page, page_size: pageSize }
  if (filters.status) params.status_filter = filters.status
  if (filters.clientType) params.client_type = filters.clientType
  if (filters.q) params.q = filters.q
  const response = await apiClient.get<LoanApplicationListItem[]>('/loans', { params })
  return readPage(response, page, pageSize)
}

export async function getLoanApplication(id: string): Promise<DecisionEngineResult> {
  const { data } = await apiClient.get<DecisionEngineResult>(`/loans/${id}`)
  return data
}

export async function createLoanApplication(payload: LoanApplicationCreate): Promise<DecisionEngineResult> {
  const { data } = await apiClient.post<DecisionEngineResult>('/loans', payload)
  return data
}

export async function submitCommitteeDecision(applicationId: string, payload: CommitteeDecisionIn) {
  const { data } = await apiClient.post(`/loans/${applicationId}/committee-decision`, payload)
  return data
}

export async function getLoanBusinessAnalysis(id: string): Promise<BusinessAnalysis> {
  const { data } = await apiClient.get<BusinessAnalysis>(`/loans/${id}/business-analysis`)
  return data
}

export async function getLoanHistory(id: string): Promise<LoanHistory> {
  const { data } = await apiClient.get<LoanHistory>(`/loans/${id}/history`)
  return data
}

// LOT 4 — explication assistée : le résultat des règles est renvoyé séparément.
export async function getAiLoanSummary(id: string): Promise<AiLoanSummary> {
  const { data } = await apiClient.post<AiLoanSummary>(`/ai/loans/${id}/summary`)
  return data
}

/** LOT 3C — le rapport d'entreprise est un PDF distinct, protégé par le cookie de session. */
export function getCompanyReportUrl(id: string): string {
  return `${API_BASE_URL}/loans/${id}/report`
}
