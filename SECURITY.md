# Política de seguridad

Essenz SecureScan forma parte del **Nivel 2 (Seguridad)** del ecosistema Essenz,
por lo que cuidamos especialmente su propia superficie de ataque.

## Reportar una vulnerabilidad

Si encuentras una vulnerabilidad **no la publiques en un issue público**.
Repórtala de forma privada desde
[Security → Report a vulnerability](https://github.com/RSNxru/essenz-securescan/security/advisories/new) con:

- Descripción del problema y su impacto.
- Pasos para reproducirlo.
- Versión / commit afectado.

Te responderemos en un plazo de 72 horas hábiles.

## Buenas prácticas ya incluidas

- Ejecución como usuario **no-root** en el contenedor.
- Cabeceras de seguridad y cookies seguras cuando `DEBUG=False`.
- Autorización opcional por **API key** (`X-API-Key`) para consumo entre servicios.
- Límite de tamaño de archivo subido (1 MB) y validación de extensión.
- Throttling de la API.
- Secretos gestionados por variables de entorno (nunca en el repositorio).
- Actualización automática de dependencias vía Dependabot.

## Alcance

La NVD API se consulta solo en modo lectura. El servicio no ejecuta el código
de las dependencias analizadas: únicamente parsea los manifiestos como texto.
