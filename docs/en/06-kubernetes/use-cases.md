# Kubernetes and Helm use cases

## Deploy an application with the chart

From the root of this repository, with your image and a Secret called `web`:

```yaml
# values.yaml
image:
  repository: registry.example.com/web
  tag: 1.4.0
port: 8080
config:
  LOG_LEVEL: info
secretName: web
resources:
  requests: { cpu: 100m, memory: 128Mi }
  limits: { memory: 256Mi }
```

```bash
kubectl create namespace web
kubectl label namespace web pod-security.kubernetes.io/enforce=restricted
kubectl -n web create secret generic web --from-env-file=web.env
helm upgrade --install web templates/helm/app -n web -f values.yaml --rollback-on-failure --timeout 5m
kubectl -n web rollout status deployment/web
```

[`labs/kubernetes/apps`](../../../labs/kubernetes/apps/web-server.yaml) has complete examples: an API with MongoDB, and another with a machine learning model on disk.

## Serve a machine learning model

| Where the model is | Advantage | Cost |
|---|---|---|
| Inside the image | Immutable, simple rollback | Large images |
| Object storage, downloaded at startup | Small image, versions | Slow start, depends on the storage |
| Shared volume | Fast | Harder to version and replicate |

Train in a Job separate from serving, and promote only if it passes the quality gate. In the lab it is trained in an `initContainer` only to be self-contained. Limit the threads (`OMP_NUM_THREADS`): libraries see the CPUs of the node, not your request.

## Update without an outage

```bash
kubectl diff -f app.yaml
kubectl apply -f app.yaml
kubectl rollout status deployment/web --timeout=5m || kubectl rollout undo deployment/web
```

It only works with a readiness probe that tells the truth, `preStop` and two compatible versions. The lab checks it by sending requests during an update.

## Roll back a release

```bash
helm history web -n web
helm get values web -n web --revision 3
helm rollback web 3 -n web --wait
```

It returns the manifests, **not** the data or the migrations. If a release stays `pending-upgrade` because the process was interrupted, confirm that nobody is deploying and roll back to the last revision that worked.

## Rotate a secret

```bash
kubectl -n web create secret generic web --from-env-file=web.env --dry-run=client -o yaml | kubectl apply -f -
kubectl -n web rollout restart deployment/web
kubectl -n web rollout status deployment/web
```

First make the server accept both credentials, then change the clients, and finally revoke the old one.

## Run a migration

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: migrate-1-4-0
spec:
  backoffLimit: 1
  activeDeadlineSeconds: 600
  ttlSecondsAfterFinished: 86400
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: migrate
          image: registry.example.com/web:1.4.0
          command: [npm, run, migrate]
          envFrom:
            - secretRef:
                name: web
```

```bash
kubectl apply -f migrate.yaml
kubectl wait --for=condition=Complete job/migrate-1-4-0 --timeout=10m
```

## Maintain a node

```bash
kubectl drain NAME --ignore-daemonsets --delete-emptydir-data --timeout=10m
kubectl get pods -A -o wide --field-selector spec.nodeName=NAME
kubectl uncordon NAME
```

If it does not finish, look at which budget prevents it:

```bash
kubectl get pdb -A
```

## Update the cluster

1. Read the notes and look for removed APIs.
2. Back up etcd and test the restoration.
3. First the control plane, one minor version at a time.
4. Then the nodes, with `drain`. The kubelet can be up to three minor versions older than the API server, never newer.

```bash
kubectl get --raw /metrics | grep apiserver_requested_deprecated_apis
```

## Variants with Kustomize

```text
base/kustomization.yaml
overlays/staging/kustomization.yaml
overlays/production/kustomization.yaml
```

```yaml
resources: [../../base]
namespace: production
images:
  - name: registry.example.com/web
    newTag: 1.4.0
replicas:
  - name: web
    count: 4
```

```bash
kubectl kustomize overlays/production
kubectl diff -k overlays/production
kubectl apply -k overlays/production
```
