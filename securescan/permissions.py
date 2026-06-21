"""
Autorización por API key para Essenz SecureScan.

Pensado para consumo máquina-a-máquina dentro del ecosistema Essenz: cada
servicio cliente envía su clave en la cabecera `X-API-Key`. Se valida contra la
lista `API_KEYS` de la configuración.

Es **opcional**: si `REQUIRE_API_KEY` es False (por defecto en desarrollo), se
permite el acceso sin clave para no entorpecer el arranque local.
"""
from django.conf import settings
from rest_framework.permissions import BasePermission

API_KEY_HEADER = "X-API-Key"


class OptionalAPIKeyPermission(BasePermission):
    """Exige una API key válida solo cuando `REQUIRE_API_KEY` está activo."""

    message = (
        f"API key inválida o ausente. Envíala en la cabecera '{API_KEY_HEADER}'."
    )

    def has_permission(self, request, view) -> bool:
        if not getattr(settings, "REQUIRE_API_KEY", False):
            return True
        provided = request.headers.get(API_KEY_HEADER)
        valid_keys = getattr(settings, "API_KEYS", [])
        return bool(provided) and provided in valid_keys
