"""Vistas de la API de Essenz SecureScan."""
import logging

from django.db import DatabaseError
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Scan
from .parsers import ManifestParseError
from .permissions import OptionalAPIKeyPermission
from .serializers import (
    ScanDetailSerializer,
    ScanListSerializer,
    ScanRequestSerializer,
    ScanResponseSerializer,
)
from .services import ScanService

logger = logging.getLogger(__name__)


class HealthView(APIView):
    """Endpoint de salud para orquestadores (Docker healthcheck, k8s probes)."""

    throttle_classes = []  # las sondas no deben verse limitadas

    @extend_schema(
        operation_id="securescan_health",
        summary="Estado del servicio",
        responses={200: OpenApiTypes.OBJECT},
        tags=["SecureScan"],
    )
    def get(self, request, *args, **kwargs):
        return Response({"status": "ok", "service": "essenz-securescan"})


class ScanView(APIView):
    """
    Recibe un manifiesto de dependencias y devuelve su análisis de vulnerabilidades.

    Acepta `multipart/form-data` con un campo `file` que contenga un
    `requirements.txt` (Python) o un `package.json` (Node).
    """

    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [OptionalAPIKeyPermission]
    throttle_scope = "scan"

    @extend_schema(
        operation_id="securescan_scan",
        summary="Escanea un manifiesto de dependencias",
        description=(
            "Sube un archivo `requirements.txt` o `package.json`. El servicio "
            "extrae las dependencias, consulta la NVD API y devuelve las "
            "vulnerabilidades (CVEs), su severidad y el nivel de riesgo general. "
            "Por defecto el resultado se guarda en el historial."
        ),
        request=ScanRequestSerializer,
        responses={
            200: ScanResponseSerializer,
            400: OpenApiResponse(
                response=OpenApiTypes.OBJECT,
                description="Archivo inválido o manifiesto no soportado.",
            ),
        },
        tags=["SecureScan"],
    )
    def post(self, request, *args, **kwargs):
        request_serializer = ScanRequestSerializer(data=request.data)
        request_serializer.is_valid(raise_exception=True)
        uploaded = request_serializer.validated_data["file"]
        persist = request_serializer.validated_data.get("persist", True)

        try:
            content = uploaded.read().decode("utf-8")
        except UnicodeDecodeError:
            return Response(
                {"detail": "El archivo no es texto UTF-8 válido."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            result = ScanService().scan_file(uploaded.name, content)
        except ManifestParseError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception:  # noqa: BLE001 — barrera de seguridad del endpoint
            logger.exception("Error inesperado escaneando %s", uploaded.name)
            return Response(
                {"detail": "Error interno durante el escaneo."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        result["scan_id"] = None
        if persist:
            try:
                scan = Scan.from_result(result)
                result["scan_id"] = scan.id
            except DatabaseError:
                # No bloqueamos la respuesta del escaneo por un fallo de guardado.
                logger.exception("No se pudo persistir el escaneo de %s", uploaded.name)

        return Response(result, status=status.HTTP_200_OK)


class ScanHistoryListView(ListAPIView):
    """Lista paginada de escaneos previos."""

    queryset = Scan.objects.all()
    serializer_class = ScanListSerializer
    permission_classes = [OptionalAPIKeyPermission]
    throttle_scope = "history"

    @extend_schema(
        operation_id="securescan_history_list",
        summary="Historial de escaneos",
        tags=["SecureScan"],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class ScanHistoryDetailView(RetrieveAPIView):
    """Detalle completo de un escaneo persistido."""

    queryset = Scan.objects.prefetch_related("dependencies__vulnerabilities")
    serializer_class = ScanDetailSerializer
    permission_classes = [OptionalAPIKeyPermission]
    throttle_scope = "history"

    @extend_schema(
        operation_id="securescan_history_detail",
        summary="Detalle de un escaneo",
        tags=["SecureScan"],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
