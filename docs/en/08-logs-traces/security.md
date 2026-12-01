# Logs and traces security

## Why they are a target

Logs and traces copy what passes through all the services, are read by many people, are kept for a long time and are sent to third parties. A token in a log is a token shared with all of them.

## Where secrets escape

| Source | Example |
|---|---|
| Headers | `Authorization`, `Cookie`, `X-API-Key` |
| URLs | `?token=`, signed URLs, reset links |
| Bodies | Forms, GraphQL with variables |
| Exceptions | The connection string in the message |
| Queries | SQL with values instead of parameters |
| Baggage | It goes out to every service that is called |
| Objects | Printing the whole user or the configuration |

## Barriers

```mermaid
flowchart LR
  A[Do not write it] --> B[Hide in the library] --> C[Hide in the collector] --> D[Access and retention]
```

1. **Allowlist** of fields: log `user.id`, not `user`.
2. A type that does not print itself for secrets (`SecretStr` in Pydantic, `redact` in pino).
3. In the collector, as a second barrier:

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

A list of forbidden patterns is never complete: it does not replace not writing it. Also check the names of spans, the events and the resource, not only the attributes.

**Test it**, with secrets that must disappear and similar values that must not change.

## Pseudonymize

A hash of an e-mail is reversed by trying e-mails. Use HMAC with a key that is kept outside of the logs and rotated:

```python
import hashlib
import hmac

pseudonym = hmac.new(key, email.lower().encode(), hashlib.sha256).hexdigest()[:16]
```

It is still personal data for whoever has the key.

## Log injection

A text of the user with line breaks invents events in text logs:

```text
login failed for ana
2026-03-01 INFO login succeeded for admin
```

JSON prevents it by escaping them. Control characters can also attack the terminal of whoever reads: do not use `cat` on others' logs, use `less` without `-R`.

## Trace headers from outside

Anyone can send `traceparent` and `baggage` to a public service:

- With the bit of sampled, they force you to store traces: limit it at the edge.
- `baggage` is input that is not trusted: never use it to authorize.
- At the public edge, start a new trace with a link, or discard the header.
- Do not send your internal context to third parties.

## Access

- Loki and Tempo have **no authentication**: `auth_enabled` only requires the header `X-Scope-OrgID`, which anyone can write. Put a proxy with authentication in front.
- The collector listens on all the interfaces only if it must receive from others, and with TLS.
- Separate by tenant what not everyone may read.
- The debug interfaces (Alloy 12345, `pprof`, `zpages`) must not be reachable.

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
        tls: { cert_file: /tls/tls.crt, key_file: /tls/tls.key, client_ca_file: /tls/ca.crt }
        max_recv_msg_size_mib: 4
```

## Integrity and audit

- Send them immediately to another machine: whoever enters deletes the local ones.
- The account that writes must not be able to delete. Object storage with retention lock for audit.
- The audit trail is separate: without sampling, with its own retention and access.
- Alert if a service stops sending.

## A secret reached the logs

1. **Revoke it.** Deleting it from the logs is not enough.
2. Stop the source, and hide it in the collector meanwhile.
3. Find out where it was copied: storage, backups, third parties, tickets, screens.
4. Delete. In Loki, if `delete_request_store` is configured:

```bash
curl -fsS -g -X POST 'http://localhost:13100/loki/api/v1/delete?query={job="shop"}|="TEXT_OF_THE_EVENT"&start=1767225600&end=1767312000'
curl -fsS http://localhost:13100/loki/api/v1/delete
```

It is processed after `delete_request_cancel_period` (24 hours by default). Do not put the secret in the query: it would be logged.

5. Review who read it, and add a test so it does not happen again.
