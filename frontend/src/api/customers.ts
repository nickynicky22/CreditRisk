import { apiClient } from './client'
import { readPage, type Paged } from './pagination'
import type { Customer, CustomerCreate, CustomerDetail, ClientType, DocumentAttachment } from '../types'

export async function listCustomers(
  q?: string,
  clientType?: ClientType,
  page = 1,
  pageSize = 20,
): Promise<Paged<Customer>> {
  const params: Record<string, string | number> = { page, page_size: pageSize }
  if (q) params.q = q
  if (clientType) params.client_type = clientType
  const response = await apiClient.get<Customer[]>('/customers', { params })
  return readPage(response, page, pageSize)
}

export async function getCustomer(id: string): Promise<CustomerDetail> {
  const { data } = await apiClient.get<CustomerDetail>(`/customers/${id}`)
  return data
}

export async function listCustomerDocuments(id: string): Promise<DocumentAttachment[]> {
  const { data } = await apiClient.get<DocumentAttachment[]>(`/customers/${id}/documents`)
  return data
}

export async function uploadCustomerDocument(id: string, formData: FormData): Promise<DocumentAttachment> {
  const { data } = await apiClient.post<DocumentAttachment>(`/customers/${id}/documents/upload`, formData)
  return data
}

// Étape 3.6.4 — téléchargement d'une pièce, après contrôle d'accès côté API.
export async function downloadCustomerDocument(
  customerId: string,
  documentId: string,
): Promise<Blob> {
  const { data } = await apiClient.get<Blob>(
    `/customers/${customerId}/documents/${documentId}/download`,
    { responseType: 'blob' },
  )
  return data
}

// LOT 2D — export du dossier réservé aux rôles conformité/audit côté API.
export async function exportCustomer(id: string): Promise<Blob> {
  const { data } = await apiClient.get<Blob>(`/customers/${id}/export`, { responseType: 'blob' })
  return data
}

export async function createCustomer(payload: CustomerCreate): Promise<Customer> {
  const { data } = await apiClient.post<Customer>('/customers', payload)
  return data
}
