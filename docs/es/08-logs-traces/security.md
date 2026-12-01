# Seguridad de logs y trazas

## Por qué son un objetivo

Los logs y trazas copian lo que pasa por todos los servicios, los lee mucha gente, se conservan mucho tiempo y se envían a terceros. Un token en un log es un token compartido con todos ellos.

## Por dónde se escapan los secretos

| Origen | Ejemplo |
|---|---|
| Headers | `Authorization`, `Cookie`, `X-API-Key` |
| URLs | `?token=`, URLs firmadas, enlaces de recuperación |
| Cuerpos | Formularios, GraphQL con variables |
| Excepciones | La cadena de conexión en el mensaje |
| Consultas | SQL con valores en lugar de parámetros |
| Baggage | Sale a cada servicio que se llama |
| Objetos | Imprimir el usuario completo o la configuración |

## Barreras

```mermaid
flowchart LR
A[No escribirlo] --> B[Ocultar en la biblioteca] --> C[Ocultar en el colector] --> D[Acceso y retención]
```

1. **Lista permitida** de campos: registra `user.id`, no `user`.
2. Un tipo que no se imprime para secretos (`SecretStr` en Pydantic, `redact` en pino).
3. En el colector, como segunda barrera:

```yaml
processors:
  attributes/private:
    actions:
      - { key: user.email, action: delete }
      - { key: http.request.header.authorization, action: delete }
  redaction:
    allow_all_keys: true
    blocked_values:
      - '4[0-9]{15}'
      - '(?i)(token|password|api_key)=[^&\s]+'
```

Una lista de patrones prohibidos nunca está completa: no sustituye a no escribirlo. Revisa también nombres de span, eventos y recurso, no solo atributos.

**Pruébalo**, con secretos que deben desaparecer y valores parecidos que no deben cambiar.

## Seudonimizar

Un hash de un correo se revierte probando correos. Usa HMAC con una clave que se guarda fuera de los logs y se rota:

```python
import hashlib
import hmac

pseudonym = hmac.new(key, email.lower().encode(), hashlib.sha256).hexdigest()[:16]
```

Sigue siendo un dato personal para quien tiene la clave.

## Inyección en logs

Un texto del usuario con saltos de línea inventa eventos en logs de texto:

```text
login failed for ana
2026-03-01 INFO login succeeded for admin
```

JSON lo impide al escaparlos. Los caracteres de control también pueden atacar la terminal de quien lee: no uses `cat` sobre logs ajenos, usa `less` sin `-R`.

## Cabeceras de traza externas

Cualquiera puede enviar `traceparent` y `baggage` a un servicio público:

- Con el bit de muestreada, te obligan a guardar trazas: limítalo en el borde.
- `baggage` es una entrada no confiable: nunca la uses para autorizar.
- En el borde público, empieza una traza nueva con un enlace, o descarta la cabecera.
- No envíes tu contexto interno a terceros.

## Acceso

- Loki y Tempo **no tienen autenticación**: `auth_enabled` solo exige la cabecera `X-Scope-OrgID`, que cualquiera puede escribir. Pon delante un proxy con autenticación.
- El colector escucha en todas las interfaces solo si debe recibir de otros, y con TLS.
- Separa por tenant lo que no todos pueden leer.
- Las interfaces de depuración (Alloy 12345, `pprof`, `zpages`) no deben ser accesibles.

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
        tls: { cert_file: /tls/tls.crt, key_file: /tls/tls.key, client_ca_file: /tls/ca.crt }
        max_recv_msg_size_mib: 4
```

## Integridad y auditoría

- Envíalos de inmediato a otra máquina: quien entra borra los locales.
- La cuenta que escribe no debe poder borrar. Almacenamiento de objetos con bloqueo de retención para auditoría.
- El registro de auditoría va aparte: sin muestreo, con su propia retención y acceso.
- Alerta si un servicio deja de enviar.

## Un secreto llegó a los logs

1. **Revócalo.** Borrarlo de los logs no basta.
2. Detén el origen, y ocúltalo en el colector mientras tanto.
3. Averigua dónde se copió: almacenamiento, respaldos, terceros, tickets, capturas.
4. Borra. En Loki, si `delete_request_store` está configurado:

```bash
curl -fsS -g -X POST 'http://localhost:13100/loki/api/v1/delete?query={job="shop"}|="TEXT_OF_THE_EVENT"&start=1767225600&end=1767312000'
curl -fsS http://localhost:13100/loki/api/v1/delete
```

Se procesa después de `delete_request_cancel_period` (24 horas por defecto). No pongas el secreto en la consulta: quedaría registrado.

5. Revisa quién lo leyó, y añade una prueba para que no se repita.
