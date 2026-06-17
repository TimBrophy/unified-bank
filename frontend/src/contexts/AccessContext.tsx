/**
 * AccessContext — active demo persona for identity switching and scoped data views.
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
import {
  fetchAccessOverview,
  fetchPersonas,
  type AccessOverview,
  type Persona,
} from '../services/accessApi'
import { getPersonaId, setPersonaId } from '../services/accessStore'

interface AccessContextValue {
  personas: Persona[]
  currentPersonaId: string
  currentPersona: Persona | null
  overview: AccessOverview | null
  setPersona: (id: string) => void
  loading: boolean
}

const AccessContext = createContext<AccessContextValue | null>(null)

export function AccessProvider({ children }: { children: ReactNode }) {
  const [personas, setPersonas] = useState<Persona[]>([])
  const [overview, setOverview] = useState<AccessOverview | null>(null)
  const [currentPersonaId, setCurrentPersonaId] = useState<string>(getPersonaId())
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false
    Promise.all([fetchPersonas(), fetchAccessOverview().catch(() => null)])
      .then(([ps, ov]) => {
        if (cancelled) return
        setPersonas(ps)
        setOverview(ov)
      })
      .catch(() => {
        /* access API unavailable — switcher hidden */
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  const setPersona = useCallback((id: string) => {
    setPersonaId(id)
    setCurrentPersonaId(id)
  }, [])

  const currentPersona = useMemo(
    () => personas.find((p) => p.id === currentPersonaId) ?? null,
    [personas, currentPersonaId],
  )

  const value = useMemo(
    () => ({ personas, currentPersonaId, currentPersona, overview, setPersona, loading }),
    [personas, currentPersonaId, currentPersona, overview, setPersona, loading],
  )

  return <AccessContext.Provider value={value}>{children}</AccessContext.Provider>
}

export function useAccess(): AccessContextValue {
  const ctx = useContext(AccessContext)
  if (!ctx) {
    throw new Error('useAccess must be used within an AccessProvider')
  }
  return ctx
}

/** Safe hook — returns null when AccessProvider is not mounted. */
export function useAccessOptional(): AccessContextValue | null {
  return useContext(AccessContext)
}
