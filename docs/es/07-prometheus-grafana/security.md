# Seguridad de Prometheus y Grafana

## Superficie

Prometheus y Alertmanager **no tienen autenticación por defecto**. Quien llega a su puerto ve tu arquitectura, versiones y tráfico, y puede silenciar alertas.

| Componente | Riesgo | Control |
|---|---|---|
| `/metrics` | Revela versiones y datos del negocio | Puerto interno, reglas de red |
| Prometheus | Consultas costosas, lectura de todo | Proxy con autenticación, límites |
| Alertmanager | Silenciar un ataque | Autenticación, revisar silencios |
| Pushgateway | Inyectar métricas falsas | Solo red interna |
| Exportadores | Algunos aceptan un destino: SSRF | Restringe quién los llama |
| Grafana | Acceso a cada fuente de datos | SSO, roles, actualizaciones |

No actives `--web.enable-admin-api` (borra datos) ni `--web.enable-lifecycle` (recarga y apaga) sin proteger el puerto.

## TLS y autenticación

`web.yml`, con `--web.config.file=web.yml`:

```yaml
tls_server_config:
  cert_file: /etc/prometheus/tls.crt
  key_file: /etc/prometheus/tls.key
  min_version: TLS12
basic_auth_users:
  grafana: $2y$12$REPLACE_WITH_A_BCRYPT_HASH
```

```bash
promtool check web-config web.yml
```

Cada comprobación de bcrypt cuesta CPU, en cada consulta: usa un costo alto solo si la contraseña es débil, y mejor una larga y aleatoria.

## Secretos

Desde archivos, no en el YAML:

```yaml
scrape_configs:
  - job_name: private
    scheme: https
    authorization:
      credentials_file: /run/secrets/token
    static_configs:
      - targets: [app.example.com]
```

- `GET /api/v1/status/config` oculta los campos conocidos, pero no un token dentro de una URL.
- En Grafana, `secureJsonData` se cifra con `secret_key`: cámbiala antes del primer uso y guárdala fuera de Git.
- Cuentas de servicio con rol mínimo y expiración, en lugar de la contraseña de `admin`.

## Datos sensibles

Una etiqueta se guarda, se copia al almacenamiento remoto y aparece en alertas. Nunca nombres, correos, documentos, tokens ni direcciones. Una métrica con pocos usuarios puede identificar a una persona incluso sin el nombre.

Borrar es difícil: necesita la API de administración, y las copias permanecen.

## Grafana

```ini
[security]
admin_password = $__file{/run/secrets/grafana_admin}
secret_key = $__file{/run/secrets/grafana_key}
cookie_secure = true
cookie_samesite = strict
disable_gravatar = true

[users]
allow_sign_up = false

[auth.anonymous]
enabled = false

[snapshots]
external_enabled = false

[analytics]
reporting_enabled = false
```

- **Un Viewer puede ejecutar cualquier consulta** en las fuentes de datos, no solo las de los paneles. Separa por organización o usa fuentes distintas si eso importa.
- Los dashboards públicos y snapshots salen de tu control.
- Una fuente de datos con URL decidida por un usuario permite alcanzar servicios internos (SSRF). Limítalo con `data_source_proxy_whitelist`.
- Los plugins son código: solo firmados, y los mínimos.
- Actualiza pronto: Grafana suele estar expuesta, y sus vulnerabilidades se explotan.

## Límites

```text
--query.timeout=30s
--query.max-concurrency=10
--query.max-samples=20000000
--storage.tsdb.retention.size=50GB
```

En cada job: `sample_limit`, `label_limit`, `label_value_length_limit`, `body_size_limit`. Un target es una entrada que no controlas.

## Lista mínima

- [ ] Ningún puerto de monitoreo accesible desde internet
- [ ] Avisos sobre silencios creados y cambios de configuración
- [ ] Watchdog esperado por un servicio externo
- [ ] Contraseña por defecto de Grafana cambiada, registro y acceso anónimo cerrados
- [ ] Límites en cada job
- [ ] Sin datos personales en las etiquetas
