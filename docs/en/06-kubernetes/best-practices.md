# Kubernetes and Helm best practices

Start from the chart [`templates/helm/app`](../../../templates/helm/app/values.yaml), which applies what follows and is tested with two real applications.

## Workloads

- Requests for CPU and memory, and a memory limit, based on measurements.
- Tell the runtime about its limit: heap of Node.js or Java, threads of numerical libraries.
- `startupProbe` for slow starts, instead of a long `initialDelaySeconds`.
- At least two replicas and a budget that **allows** at least one eviction.
- `maxUnavailable: 0` with `maxSurge: 1` so as not to lose capacity when updating.
- Orderly shutdown: `preStop`, handle `SIGTERM`, and a longer grace period than both.
- Immutable images: a version or a digest, never `latest`.
- Logs to `stdout`, in JSON.
- `enableServiceLinks: false`: without it, Services inject variables that may collide with yours.

## Configuration

| Form | Updated without restarting? |
|---|---|
| Environment variable | No |
| Mounted volume | Yes, after a while, if the application reads it again |
| Volume with `subPath` | No |

To restart when it changes, annotate the pod with its checksum:

```yaml
annotations:
  checksum/config: '{{ toJson .Values.config | sha256sum }}'
```

## Migrations

Two versions coexist during an update. Change in compatible steps:

1. **Expand:** add the column, without removing the old one.
2. **Migrate:** write to both, copy the data.
3. **Contract:** remove the old one in a later version.

Run them in a Job, not at the start of each copy: several would compete.

## Charts

- Include the name of the release in every name and selector, so that two installations do not collide.
- `selector` is immutable: do not include the version.
- `quote` for strings, `toYaml` with `nindent` for structures.
- `values.schema.json` rejects invalid values before reaching the cluster.
- Do not define `replicas` if an HPA controls it: each upgrade would overwrite it.
- Do not pass secrets in values: they stay in the history of the release. Reference an existing Secret.
- `helm.sh/resource-policy: keep` on data that must survive an uninstall.
- Check with `helm lint --strict`, `helm template` and `kubectl apply --dry-run=server`.

## Operation

- All changes through Git. A manual one is reverted by the next deploy.
- A namespace per application and environment, with `ResourceQuota` and `LimitRange`.
- Separate clusters for production. A namespace is not a strong security boundary.
- Back up etcd **and** the volumes, and restore them regularly.
- Update at least every few months: each minor version has about 14 months of support.

## CronJobs

- `concurrencyPolicy: Forbid`, `activeDeadlineSeconds` and a low `backoffLimit`.
- Set `timeZone` explicitly.
- Idempotent: it can run twice, or not at all.
