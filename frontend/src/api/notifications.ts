import { apiClient } from './client'
import { readPage, PAGE_SIZE, type Paged } from './pagination'
import type { InternalNotification } from '../types'

export async function listNotifications(
  unreadOnly = false,
  page = 1,
  pageSize = PAGE_SIZE,
): Promise<Paged<InternalNotification>> {
  const response = await apiClient.get<InternalNotification[]>('/notifications', {
    params: { unread_only: unreadOnly, page, page_size: pageSize },
  })
  return readPage(response, page, pageSize)
}

export async function getUnreadCount(): Promise<number> {
  const { data } = await apiClient.get<{ unread: number }>('/notifications/unread-count')
  return data.unread
}

export async function markNotificationRead(id: number): Promise<InternalNotification> {
  const { data } = await apiClient.post<InternalNotification>(`/notifications/${id}/read`)
  return data
}

export async function markAllNotificationsRead(): Promise<number> {
  const { data } = await apiClient.post<{ status: string; updated: number }>(
    '/notifications/read-all',
  )
  return data.updated
}
