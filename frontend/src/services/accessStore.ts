/**
 * Persona store — singleton for the active demo identity.
 *
 * Non-React API clients read the current persona and attach X-Demo-Persona.
 * AccessContext keeps this in sync with React state and localStorage.
 */

const STORAGE_KEY = 'demo-persona'
const DEFAULT_PERSONA = 'full_access'

let currentPersonaId: string =
  (typeof localStorage !== 'undefined' && localStorage.getItem(STORAGE_KEY)) || DEFAULT_PERSONA

const listeners = new Set<(id: string) => void>()

export function getPersonaId(): string {
  return currentPersonaId
}

export function setPersonaId(id: string): void {
  currentPersonaId = id
  try {
    localStorage.setItem(STORAGE_KEY, id)
  } catch {
    /* ignore storage failures */
  }
  listeners.forEach((fn) => fn(id))
}

export function subscribePersona(fn: (id: string) => void): () => void {
  listeners.add(fn)
  return () => listeners.delete(fn)
}

export function personaHeaders(): Record<string, string> {
  return { 'X-Demo-Persona': currentPersonaId }
}
