"""
Construcción de cadenas CPE (Common Platform Enumeration) para la NVD.

La NVD indexa las vulnerabilidades por CPE, no por nombre libre. Resolver el
CPE exacto de cada paquete requeriría consultar la *Products API*; como base
pragmática construimos un `virtualMatchString` con comodín en el vendor, que la
NVD acepta para correlacionar producto + versión.

Formato CPE 2.3:
    cpe:2.3:<part>:<vendor>:<product>:<version>:<update>:<edition>:<lang>:...
    part 'a' = application.

Ejemplo:
    django 5.0.6 → cpe:2.3:a:*:django:5.0.6:*:*:*:*:*:*:*
"""
from __future__ import annotations

import re

_PRODUCT_CLEAN_RE = re.compile(r"[^a-z0-9._-]+")

# Algunos paquetes npm con scope (@scope/name) → la NVD indexa solo "name".
_SCOPED_NPM_RE = re.compile(r"^@[^/]+/")


def normalize_product(name: str, ecosystem: str) -> str:
    """Normaliza el nombre del paquete al formato que usa el campo `product` del CPE."""
    product = name.strip().lower()
    if ecosystem == "npm":
        product = _SCOPED_NPM_RE.sub("", product)
    product = _PRODUCT_CLEAN_RE.sub("_", product)
    return product.strip("_")


def build_virtual_match_string(name: str, version: str | None, ecosystem: str) -> str:
    """
    Devuelve un `cpe:2.3:...` con comodines, apto para el parámetro
    `virtualMatchString` de la NVD API.
    """
    product = normalize_product(name, ecosystem)
    version_field = version if version else "*"
    return f"cpe:2.3:a:*:{product}:{version_field}:*:*:*:*:*:*:*"
