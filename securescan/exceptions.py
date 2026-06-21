"""
Manejo de errores consistente para toda la API.

Envuelve las respuestas de error de DRF en una envoltura estable
`{"error": {...}}` para que los consumidores del ecosistema Essenz tengan un
contrato de error uniforme.
"""
import logging

from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    response = drf_exception_handler(exc, context)
    if response is None:
        # Excepción no controlada por DRF: la registra la barrera de la vista.
        return None

    response.data = {
        "error": {
            "status_code": response.status_code,
            "detail": response.data,
        }
    }
    return response
