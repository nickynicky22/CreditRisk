import { apiClient } from './client'
import { readPage, type Paged } from './pagination'
import type { Role, User } from '../types'

export interface UserCreateInput {
  email: string
  password: string
  full_name: string
  role: Role
  agency?: string | null
}

export async function listUsers(page = 1, pageSize = 20): Promise<Paged<User>> {
  const response = await apiClient.get<User[]>('/users', { params: { page, page_size: pageSize } })
  return readPage(response, page, pageSize)
}

export async function createUser(payload: UserCreateInput): Promise<User> {
  const { data } = await apiClient.post<User>('/users', payload)
  return data
}
