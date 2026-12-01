# Prometheus and Grafana security

## Surface

Prometheus and Alertmanager have **no authentication by default**. Whoever reaches their port sees your architecture, versions and traffic, and can silence alerts.

| Component | Risk | Control |
|---|---|---|
| `/metrics` | Reveals versions and business data | Internal port, network rules |
| Prometheus | Expensive queries, reading everything | Proxy with authentication, limits |
| Alertmanager | Silencing an attack | Authentication, reviewing silences |
| Pushgateway | Injecting false metrics | Internal network only |
| Exporters | Some accept a destination: SSRF | Restrict who calls them |
| Grafana | Access to every data source | SSO, roles, updates |

Do not enable `--web.enable-admin-api` (deletes data) or `--web.enable-lifecycle` (reload and shut down) without protecting the port.

## TLS and authentication

`web.yml`, with `--web.config.file=web.yml`:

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

Each bcrypt check costs CPU, with each query: use a high cost only if the password is weak, and better a long random one.

## Secrets

From files, not in the YAML:

```yaml
scrape_configs:
  - job_name: private
    scheme: https
    authorization:
      credentials_file: /run/secrets/token
    static_configs:
      - targets: [app.example.com]
```

- `GET /api/v1/status/config` hides known fields, but not a token inside a URL.
- In Grafana, `secureJsonData` is encrypted with `secret_key`: change it before the first use and keep it outside Git.
- Service accounts with a minimum role and an expiration, instead of the password of `admin`.

## Sensitive data

A label is stored, copied to remote storage and shown in alerts. Never names, e-mails, documents, tokens or addresses. A metric with few users can identify a person even without the name.

Deleting is difficult: it needs the admin API, and the copies remain.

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

- **A Viewer can run any query** on the data sources, not only those of the panels. Separate by organization or use different data sources if that matters.
- Public dashboards and snapshots leave your control.
- A data source with a URL decided by a user allows reaching internal services (SSRF). Limit it with `data_source_proxy_whitelist`.
- Plugins are code: only signed ones, and as few as possible.
- Update soon: Grafana is usually exposed, and its vulnerabilities are exploited.

## Limits

```text
--query.timeout=30s
--query.max-concurrency=10
--query.max-samples=20000000
--storage.tsdb.retention.size=50GB
```

In each job: `sample_limit`, `label_limit`, `label_value_length_limit`, `body_size_limit`. A target is an input that you do not control.

## Minimum checklist

- [ ] No monitoring port reachable from the internet
- [ ] Alerts about silences created and about changes of configuration
- [ ] Watchdog expected by an external service
- [ ] Default password of Grafana changed, sign up and anonymous access closed
- [ ] Limits in every job
- [ ] No personal data in labels
