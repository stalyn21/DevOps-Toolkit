# Prometheus and Grafana

Prometheus collects numbers over time, answers questions about them and decides when to warn. Grafana shows them. Together they answer "is it working for the users?" before the users tell you.

1. [Concepts](concepts.md): metrics, labels, PromQL, percentiles and SLO
2. [Architecture](architecture.md): components, discovery, high availability and storage
3. [Commands](commands.md): PromQL, promtool, amtool and API reference
4. [Best practices](best-practices.md): instrument, alert and design dashboards
5. [Use cases](use-cases.md): instrument an API, SLO, batch jobs, models in production
6. [Troubleshooting](troubleshooting.md): from the symptom to the cause
7. [Security](security.md): access, secrets and sensitive data
8. [Lab](lab.md): fifteen exercises and real alerts

## Quick decisions

| Question | Answer |
|---|---|
| Counter or gauge? | Counter if it only grows; gauge if it goes up and down |
| `rate` or `sum` first? | Always `sum(rate(...))` |
| Percentile of several instances? | `histogram_quantile` over the sum of buckets, never an average |
| May I use the user or the URL as a label? | No: cardinality |
| What do I alert on? | On what the user suffers |
| What window in a dashboard? | `$__rate_interval` |
| Pushgateway? | Only for batch jobs that end |
| Billing or audit? | No: metrics are approximate |
