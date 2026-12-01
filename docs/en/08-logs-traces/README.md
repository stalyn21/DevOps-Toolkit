# Logs and traces

Metrics say that something is wrong. A trace says where, and the logs say why. OpenTelemetry produces them in a standard way, Loki and Tempo store them, and Grafana joins them.

1. [Concepts](concepts.md): events, streams, spans, context and sampling
2. [Architecture](architecture.md): collection, storage and correlation
3. [Commands](commands.md): LogQL, TraceQL, logcli, Alloy and collector reference
4. [Best practices](best-practices.md): write useful logs and spans
5. [Use cases](use-cases.md): instrument, propagate, sample, investigate
6. [Troubleshooting](troubleshooting.md): from the symptom to the cause
7. [Security](security.md): private data, access and integrity
8. [Lab](lab.md): nineteen exercises, and all the signals joined in Grafana

## Quick decisions

| Question | Answer |
|---|---|
| What format for logs? | JSON, one line per event, to `stdout` |
| The user as a label in Loki? | No. In the line, or in structured metadata |
| Log, metric or span? | How many: metric. Where the time goes: span. What happened: log |
| Identifiers in the name of a span? | No. The template of the route, and the detail in attributes |
| Head or tail sampling? | Tail, if losing errors is not acceptable |
| Where are secrets hidden? | Not writing them. The collector is the second barrier |
| SDK of the vendor or OpenTelemetry? | OpenTelemetry: changing destination is configuration |
