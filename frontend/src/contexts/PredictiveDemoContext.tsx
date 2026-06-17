/**
 * PredictiveDemoContext — presenter control for the predictive early-warning moment.
 *
 * Holds the persona-scoped pool of entities with a predictive story and the one
 * the presenter has chosen to "trigger". State persists to localStorage so
 * navigating between pages keeps the revealed alert.
 */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { fetchPredictiveCandidates, type PredictiveAlert } from '../services/monitoringApi'
import { useAccess } from './AccessContext'

const STORAGE_KEY = 'demo.predictive.triggered'

interface PredictiveDemoValue {
  candidates: PredictiveAlert[]
  triggered: string | null
  triggeredAlert: PredictiveAlert | null
  loading: boolean
  trigger: (machineName: string) => void
  reset: () => void
}

const PredictiveDemoContext = createContext<PredictiveDemoValue | null>(null)

function readStored(): string | null {
  try {
    return localStorage.getItem(STORAGE_KEY)
  } catch {
    return null
  }
}

export function PredictiveDemoProvider({ children }: { children: ReactNode }) {
  const { currentPersonaId } = useAccess()
  const [candidates, setCandidates] = useState<PredictiveAlert[]>([])
  const [loading, setLoading] = useState(true)
  const [triggered, setTriggered] = useState<string | null>(readStored)

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    fetchPredictiveCandidates()
      .then((r) => {
        if (cancelled) return
        const list = r.alerts ?? []
        setCandidates(list)
        setTriggered((cur) => (cur && list.some((a) => a.machine_name === cur) ? cur : null))
      })
      .catch(() => {
        if (!cancelled) setCandidates([])
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [currentPersonaId])

  useEffect(() => {
    try {
      if (triggered) localStorage.setItem(STORAGE_KEY, triggered)
      else localStorage.removeItem(STORAGE_KEY)
    } catch {
      /* localStorage unavailable */
    }
  }, [triggered])

  const trigger = useCallback((machineName: string) => setTriggered(machineName), [])
  const reset = useCallback(() => setTriggered(null), [])

  const triggeredAlert = useMemo(
    () => candidates.find((a) => a.machine_name === triggered) ?? null,
    [candidates, triggered],
  )

  const value = useMemo(
    () => ({ candidates, triggered, triggeredAlert, loading, trigger, reset }),
    [candidates, triggered, triggeredAlert, loading, trigger, reset],
  )

  return <PredictiveDemoContext.Provider value={value}>{children}</PredictiveDemoContext.Provider>
}

export function usePredictiveDemo(): PredictiveDemoValue {
  const ctx = useContext(PredictiveDemoContext)
  if (!ctx) {
    throw new Error('usePredictiveDemo must be used within a PredictiveDemoProvider')
  }
  return ctx
}
