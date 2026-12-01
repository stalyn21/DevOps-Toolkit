# Kubernetes and Helm

Kubernetes keeps the state you declare: how many copies, with which resources and who can reach them. Helm packages those declarations and versions their installations.

1. [Concepts](concepts.md): objects, reconciliation, resources and probes
2. [Architecture](architecture.md): components, network, storage and deployment strategies
3. [Commands](commands.md): kubectl and Helm reference
4. [Best practices](best-practices.md): workloads, charts and operation
5. [Use cases](use-cases.md): deploy, migrate, roll back, upgrade the cluster
6. [Troubleshooting](troubleshooting.md): from the symptom to the cause
7. [Security](security.md): RBAC, pods, network, secrets and images
8. [Lab](lab.md): fourteen exercises and two real applications

## Quick decisions

| Question | Answer |
|---|---|
| Do I need Kubernetes? | Not for one server: Docker Compose is enough |
| Deployment or StatefulSet? | Deployment, unless each copy needs its own identity or disk |
| A database in the cluster? | Prefer a managed service, or an operator |
| CPU limit? | Requests always. Limit only if you need to isolate |
| Memory limit? | Always |
| Does liveness check the database? | No. Readiness may |
| Helm or Kustomize? | Helm to distribute, Kustomize for variants of your own |
| A release failed? | `helm history`, and `helm rollback` |
