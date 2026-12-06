import { apiClient, API_BASE_URL } from './client'

export async function getReportingProfile(profile: string, params?: Record<string, string | number | undefined>): Promise<any> {
  const { data } = await apiClient.get(`/reporting/profiles/${profile}`, { params })
  return data
}

export async function getDataQuality(): Promise<any> {
  const { data } = await apiClient.get('/reporting/data-quality')
  return data
}

export async function getMonthlyState(month?: string): Promise<any> {
  const { data } = await apiClient.get('/reporting/monthly-states', { params: month ? { month } : undefined })
  return data
}

export function monthlyExportUrl(format: 'xlsx' | 'pdf', month?: string): string {
  // L'export est une navigation directe : le cookie HttpOnly accompagne la requête.
  const base = API_BASE_URL.replace(/\/$/, '')
  const q = month ? `?month=${encodeURIComponent(month)}` : ''
  return `${base}/reporting/monthly-states/export.${format}${q}`
}