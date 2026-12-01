# Buenas prácticas de seguridad

Plantillas en [`templates/security`](../../../templates/security/verify-image.sh), probadas en el laboratorio.

## Código

| Vulnerabilidad | En lugar de | Usa |
|---|---|---|
| Inyección SQL | Unir texto, escapar a mano | Parámetros; nombres de columnas de una lista fija |
| Inyección de comandos | `shell=True`, `system` | Una lista de argumentos, y `--` |
| Path traversal | `startswith`, quitar `..` | Resolver la ruta y comprobar que está dentro |
| XSS | Unir HTML | Un motor de plantillas que escape, CSP |
| SSRF | Buscar textos prohibidos en la URL | Analizar, lista de dominios, resolver y exigir direcciones públicas |
| Deserialización | `pickle`, `yaml.load` | JSON con esquema, `yaml.safe_load` |
| Autorización rota | Comprobar solo la sesión | Filtrar por el dueño en la propia consulta |
| CSRF | Solo la cookie | `SameSite`, token, verificar `Origin` |
| Carrera | Comprobar y luego actuar | Una operación atómica, o un bloqueo |

En SSRF, entre comprobar y conectar el DNS puede cambiar su respuesta: conéctate a la **dirección que verificaste**, no sigas redirecciones sin volver a comprobarlas, y restringe la red de salida.

## Contraseñas

- Argon2id (19 MiB, 2 iteraciones) o scrypt (N=2^17, r=8, p=1), con los parámetros en el valor. El laboratorio usa menos para ejecutarse rápido.
- Compara en tiempo constante.
- Recalcula al entrar si los parámetros son antiguos.
- Longitud de 12 o más, sin reglas de composición ni cambios forzados; rechaza las filtradas.
- Limita intentos por cuenta **y** por dirección. La misma respuesta exista o no el usuario.
- MFA, preferiblemente passkeys: resisten el phishing.

## Secretos

- No en el código, la imagen, los argumentos, la URL ni los logs.
- Con vencimiento y responsable. Lo que no se puede rotar sin miedo ya es un incidente.
- Uno por servicio y entorno.
- Un prefijo reconocible en tus propios tokens (`acme_`): así se detectan.
- Excepciones del escáner por **valor exacto**, nunca por carpeta: las pruebas y la documentación también filtran reales.

## Dependencias

- Lockfile con hashes, e instalación que lo exija (`npm ci`, `uv sync --frozen`, `--require-hashes`).
- Un solo índice. Con `--extra-index-url`, pip elige la versión más alta de **cualquiera**.
- Espera unos días antes de adoptar una versión nueva, salvo correcciones de seguridad. Las maliciosas suelen descubrirse en horas o días.
- No ejecutes scripts de instalación si no hace falta.
- Antes de añadir una: ¿es necesaria? ¿quién la mantiene? ¿qué arrastra?
- Elimina las que no se usan.

## Pipeline

- Permisos mínimos (`permissions: {}` y subir por job).
- Actions fijadas a un commit, con la versión en un comentario.
- Valores del evento mediante variables de entorno, nunca `${{ }}` dentro de un script.
- Nada de `pull_request_target` con el código del pull request.
- `persist-credentials: false`.
- OIDC en lugar de claves; entornos con aprobación para producción.
- Runners efímeros. Nunca runners propios en repositorios públicos.

Listo para copiar: [`scan.yml`](../../../templates/security/scan.yml).

## Verificar

- Por digest, con la identidad o clave esperada, y para **qué** se firmó (entorno).
- Lo que se verifica es lo que se despliega: pasa el digest al paso siguiente.
- Una verificación cuyo resultado se ignora (`|| true`) es peor que ninguna.
- Prueba que **rechaza**: sin firma, otra clave, otro repositorio, otro entorno.

## Cabeceras de seguridad

```text
Strict-Transport-Security: max-age=31536000; includeSubDomains
Content-Security-Policy: default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'
X-Content-Type-Options: nosniff
Referrer-Policy: no-referrer
Set-Cookie: __Host-session=...; Secure; HttpOnly; SameSite=Lax; Path=/
```
