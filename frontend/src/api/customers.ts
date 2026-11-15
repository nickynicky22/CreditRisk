import { apiClient } from './client'
import { readPage, type Paged } from './pagination'
import type { Customer, CustomerCreate, ClientType } from '../types'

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

export async function getCustomer(id: string): Promise<Customer> {
  const { data } = await apiClient.get<Customer>(`/customers/${id}`)
  return data
}

export async function createCustomer(payload: CustomerCreate): Promise<Customer> {
  const { data } = await apiClient.post<Customer>('/customers', payload)
  return data
}
