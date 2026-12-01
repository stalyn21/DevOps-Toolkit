# Diagnóstico de seguridad

## Método

No desactives la verificación para "ver si funciona" (`-k`, `--insecure`, `verify=False`, `--no-verify`): se queda ahí. Averigua **qué** comprobación falla.

## certificate verify failed

```bash
openssl s_client -connect example.com:443 -servername example.com -showcerts </dev/null
openssl verify -CAfile ca.crt -untrusted intermediate.crt server.crt
date -u
```

| Mensaje | Causa |
|---|---|
| `unable to get local issuer certificate` | El servidor no envía la intermedia, o no confías en la autoridad |
| `self-signed certificate in certificate chain` | Autoridad privada: añade **esa**, no desactives |
| `certificate has expired` / `not yet valid` | Fechas, o el reloj |
| `Hostname mismatch` | El nombre no está en `subjectAltName` |
| `unsuitable certificate purpose` | `extendedKeyUsage` no incluye serverAuth |
| `ee key too small`, `ca md too weak` | Clave corta o SHA-1 |
| `key values mismatch` | La clave no es la del certificado |
| Funciona en el navegador, pero no en curl | El navegador descarga la intermedia que falta |

## gitleaks no encuentra nada, o demasiado

- Una configuración propia **reemplaza** las reglas, salvo con `[extend] useDefault = true`.
- `keywords` es un filtro previo: si no aparece ninguna, la regla no se evalúa.
- Ancla con `\b`, o coincidirá con partes de otras palabras.
- `regexTarget = "line"` en una excepción también oculta un secreto real de la misma línea: usa `secret`.
- `gitleaks git` solo mira commits; `gitleaks dir`, archivos.

## sops

| Mensaje | Causa |
|---|---|
| `no matching creation rules found` | `path_regex` no coincide con la ruta desde `.sops.yaml` |
| `Failed to get the data key` | Tu clave no está entre los destinatarios, o falta `SOPS_AGE_KEY_FILE` |
| `MAC mismatch` | Se editó sin sops: recupéralo de Git |
| Se cifra todo | Falta `encrypted_regex` |
| Quien se fue aún puede leerlo | Clave de datos sin rotar, y versiones antiguas en Git |

## cosign

| Mensaje | Causa |
|---|---|
| `no signatures found` | Sin firma, o el tag apunta a otro digest |
| `no matching signatures` | Otra clave o identidad, o no coinciden las anotaciones |
| `error getting signing config from TUF` | Sin internet: `--use-signing-config=false` |
| La identidad no coincide | Incluye la **ruta del workflow y la referencia**: compárala literalmente |
| No funciona con una copia de la imagen | Copia también las firmas: `cosign copy` |

`--insecure-ignore-tlog` renuncia al registro público, que revela usos de tu clave que no hiciste. Solo sin internet.

## pip: hashes are required, hashes do not match

- `In --require-hashes mode, all requirements must have their versions pinned`: también las transitivas. Genera el archivo con `uv pip compile --generate-hashes` o `pip-compile`.
- `THESE PACKAGES DO NOT MATCH THE HASHES`: no copies el nuevo. Averigua por qué cambió: otra plataforma, o un archivo alterado.

## Token inválido

```bash
python3 -c 'import base64, json, sys; print([json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4))) for p in sys.argv[1].split(".")[:2]])' "$TOKEN"
```

Mira `exp` (reloj), `aud`, `iss` y el algoritmo. No pegues tokens reales en páginas web.

## zizmor

| Hallazgo | Corrección |
|---|---|
| `template-injection` | El valor, a una variable de entorno |
| `dangerous-triggers` | `pull_request`, o separar en dos workflows |
| `excessive-permissions` | `permissions: {}` y por job |
| `unpinned-uses` | Commit de 40 caracteres |
| `artipacked` | `persist-credentials: false` |
| `cache-poisoning` | Sin caché compartida en lo que publica |

## Demasiadas vulnerabilidades

1. Actualiza la imagen base: suele eliminar la mayoría.
2. Una base más pequeña (slim, distroless).
3. Solo las que tienen corrección.
4. Prioriza: explotadas y expuestas primero.
5. VEX con justificación para las que no te afectan, y fecha de revisión.
