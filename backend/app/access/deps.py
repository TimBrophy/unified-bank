"""FastAPI dependencies for persona-scoped demo requests."""

from fastapi import Request

from .personas import PERSONA_HEADER, Persona, get_persona


def active_persona(request: Request) -> Persona:
    """Resolve persona from the X-Demo-Persona header."""
    return get_persona(request.headers.get(PERSONA_HEADER))
