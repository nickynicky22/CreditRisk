import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listNotifications, markAllNotificationsRead, markNotificationRead } from '../api/notifications'
import { extractErrorMessage } from '../api/client'
import type { InternalNotification } from '../types'
import { formatDate } from '../lib/formatters'
import { Alert } from '../components/ui/Alert'
import { Button } from '../components/ui/Button'

export function NotificationsPage() {
  const [items, setItems] = useState<InternalNotification[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  function load() {
    setLoading(true)
    setError(null)
    listNotifications(false, 1)
      .then((result) => setItems(result.items))
      .catch((err) => setError(extractErrorMessage(err)))
      .finally(() => setLoading(false))
  }

  useEffect(load, [])

  async function handleRead(item: InternalNotification) {
    try {
      await markNotificationRead(item.id)
      load()
    } catch (err) {
      setError(extractErrorMessage(err))
    }
  }

  async function handleReadAll() {
    try {
      const updated = await markAllNotificationsRead()
      setNotice(`${updated} notification${updated > 1 ? 's' : ''} marquée${updated > 1 ? 's' : ''} comme lue${updated > 1 ? 's' : ''}.`)
      load()
    } catch (err) {
      setError(extractErrorMessage(err))
    }
  }

  const unread = items.filter((item) => !item.read_at).length

  return (
    <div className="mx-auto max-w-3xl px-4 py-8 sm:px-6 md:px-10 md:py-12">
      <div className="flex flex-wrap items-end justify-between gap-4 mb-6">
        <div>
          <h1 className="font-display text-2xl">Notifications</h1>
          <p className="text-sm text-[var(--color-mineral)] mt-1">
            {unread === 0 ? 'Aucune notification non lue.' : `${unread} notification${unread > 1 ? 's' : ''} non lue${unread > 1 ? 's' : ''}.`}
          </p>
        </div>
        <Button variant="secondary" onClick={handleReadAll} disabled={unread === 0}>
          Tout marquer comme lu
        </Button>
      </div>

      {error && <Alert>{error}</Alert>}
      {notice && <Alert variant="success">{notice}</Alert>}

      {loading ? (
        <p role="status" className="text-sm text-[var(--color-mineral)]">Chargement...</p>
      ) : items.length === 0 ? (
        <p className="text-sm text-[var(--color-mineral)]">Aucune notification pour le moment.</p>
      ) : (
        <ul className="border-t border-[var(--color-line)]">
          {items.map((item) => (
            <li key={item.id} className="border-b border-[var(--color-line)] py-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="text-sm font-medium">
                    {!item.read_at && <span aria-label="non lue" className="mr-2 inline-block h-2 w-2 rounded-full bg-[var(--color-charcoal)]" />}
                    {item.title}
                  </p>
                  <p className="text-sm text-[var(--color-mineral)] mt-1 break-words">{item.message}</p>
                  <p className="text-xs font-mono-num text-[var(--color-mineral)] mt-2">{formatDate(item.created_at)}</p>
                </div>
                <div className="flex items-center gap-3">
                  {item.link && (
                    <Link to={item.link} className="text-xs underline underline-offset-2">
                      Ouvrir
                    </Link>
                  )}
                  {!item.read_at && (
                    <button type="button" onClick={() => handleRead(item)} className="text-xs underline underline-offset-2 text-[var(--color-mineral)]">
                      Marquer comme lue
                    </button>
                  )}
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
