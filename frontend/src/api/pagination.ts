import type { AxiosResponse } from 'axios'

// LOT 5 — le corps reste un tableau ; le total et la page sont dans les en-têtes
// exposés par CORS (X-Total-Count, X-Total-Pages, X-Page, X-Page-Size).
export interface Paged<T> {
  items: T[]
  total: number
  page: number
  pageSize: number
}

export function readPage<T>(
  response: AxiosResponse<T[]>,
  fallbackPage: number,
  fallbackSize: number,
): Paged<T> {
  const headers = response.headers ?? {}
  const total = Number(headers['x-total-count'])
  const page = Number(headers['x-page'])
  const pageSize = Number(headers['x-page-size'])
  return {
    items: response.data,
    total: Number.isFinite(total) ? total : response.data.length,
    page: Number.isFinite(page) ? page : fallbackPage,
    pageSize: Number.isFinite(pageSize) ? pageSize : fallbackSize,
  }
}

export const PAGE_SIZE = 20
