"""
Parsers de manifiestos de dependencias.

Convierten el contenido crudo de un `requirements.txt` o un `package.json`
en una lista normalizada de objetos `Dependency` que el resto del servicio
puede analizar sin preocuparse del formato de origen.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Dependency:
    """Una dependencia normalizada extraída de un manifiesto."""

    name: str
    version: str | None  # None cuando el manifiesto no fija una versión exacta
    ecosystem: str  # "pypi" | "npm"

    def as_dict(self) -> dict:
        return {
            "name": self.name,
            "version": self.version,
            "ecosystem": self.ecosystem,
        }


class ManifestParseError(ValueError):
    """Se lanza cuando el contenido del manifiesto no puede interpretarse."""


# --- requirements.txt -------------------------------------------------------

# Captura: nombre, operador (==, >=, ~=, etc.) y versión.
# Soporta extras tipo "requests[security]==2.32.3".
_REQ_LINE_RE = re.compile(
    r"^\s*(?P<name>[A-Za-z0-9._-]+)\s*(?:\[[^\]]+\])?\s*"
    r"(?:(?P<op>==|===|~=|>=|<=|>|<|!=)\s*(?P<version>[A-Za-z0-9.*+!_-]+))?"
)


def parse_requirements_txt(content: str) -> list[Dependency]:
    """Extrae dependencias de un archivo `requirements.txt`."""
    deps: list[Dependency] = []
    for raw in content.splitlines():
        line = raw.strip()
        # Ignora comentarios, líneas vacías, flags (-r, -e) y URLs/VCS.
        if not line or line.startswith(("#", "-")):
            continue
        if any(token in line for token in ("://", "git+", "@")):
            continue

        match = _REQ_LINE_RE.match(line)
        if not match:
            continue
        name = match.group("name")
        if not name:
            continue
        # Solo tratamos "==" / "===" como versión fija y consultable con certeza.
        op = match.group("op")
        version = match.group("version") if op in {"==", "==="} else None
        deps.append(Dependency(name=name, version=version, ecosystem="pypi"))
    return deps


# --- package.json -----------------------------------------------------------

# Limpia prefijos de rango semver comunes (^, ~, >=, etc.) para quedarnos
# con una versión base aproximada.
_SEMVER_CLEAN_RE = re.compile(r"^[\^~>=<\s]*")


def _clean_npm_version(spec: str) -> str | None:
    if not spec or spec in {"*", "latest"} or spec.startswith(("http", "git", "file:")):
        return None
    cleaned = _SEMVER_CLEAN_RE.sub("", spec).strip()
    # Si tras limpiar queda algo tipo "1.2.x" o un rango, nos quedamos con el
    # primer token numérico; si no parece versión, devolvemos None.
    token = cleaned.split()[0] if cleaned else ""
    return token or None


def parse_package_json(content: str) -> list[Dependency]:
    """Extrae dependencias de un archivo `package.json`."""
    try:
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ManifestParseError(f"package.json inválido: {exc}") from exc

    if not isinstance(data, dict):
        raise ManifestParseError("El package.json no tiene un objeto raíz válido.")

    deps: list[Dependency] = []
    for section in ("dependencies", "devDependencies", "peerDependencies"):
        block = data.get(section) or {}
        if not isinstance(block, dict):
            continue
        for name, spec in block.items():
            version = _clean_npm_version(str(spec))
            deps.append(Dependency(name=name, version=version, ecosystem="npm"))
    return deps


# --- dispatcher -------------------------------------------------------------

def parse_manifest(filename: str, content: str) -> list[Dependency]:
    """
    Selecciona el parser según el nombre del archivo.

    Levanta `ManifestParseError` si el archivo no está soportado.
    """
    lowered = filename.lower()
    if lowered.endswith("package.json"):
        return parse_package_json(content)
    if lowered.endswith(".txt") or "requirements" in lowered:
        return parse_requirements_txt(content)
    raise ManifestParseError(
        "Archivo no soportado. Sube un 'requirements.txt' o un 'package.json'."
    )
