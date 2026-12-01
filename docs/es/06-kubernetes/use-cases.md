# Casos de uso de Kubernetes y Helm

## Desplegar una aplicación con el chart

Desde la raíz de este repositorio, con tu imagen y un Secret llamado `web`:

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

[`labs/kubernetes/apps`](../../../labs/kubernetes/apps/web-server.yaml) tiene ejemplos completos: una API con MongoDB, y otra con un modelo de machine learning en disco.

## Servir un modelo de machine learning

| Dónde está el modelo | Ventaja | Costo |
|---|---|---|
| Dentro de la imagen | Inmutable, reversión simple | Imágenes grandes |
| Almacenamiento de objetos, descargado al iniciar | Imagen pequeña, versiones | Arranque lento, depende del almacenamiento |
| Volumen compartido | Rápido | Más difícil de versionar y replicar |

Entrena en un Job separado del servicio, y promueve solo si pasa el control de calidad. En el laboratorio se entrena en un `initContainer` solo para que sea autónomo. Limita los hilos (`OMP_NUM_THREADS`): las bibliotecas ven las CPU del nodo, no tu request.

## Actualizar sin corte

```bash
kubectl diff -f app.yaml
kubectl apply -f app.yaml
kubectl rollout status deployment/web --timeout=5m || kubectl rollout undo deployment/web
```

Solo funciona con un readiness probe que diga la verdad, `preStop` y dos versiones compatibles. El laboratorio lo comprueba enviando peticiones durante una actualización.

## Revertir un release

```bash
helm history web -n web
helm get values web -n web --revision 3
helm rollback web 3 -n web --wait
```

Devuelve los manifiestos, **no** los datos ni las migraciones. Si un release queda en `pending-upgrade` porque se interrumpió el proceso, confirma que nadie está desplegando y vuelve a la última revisión que funcionó.

## Rotar un secreto

```bash
kubectl -n web create secret generic web --from-env-file=web.env --dry-run=client -o yaml | kubectl apply -f -
kubectl -n web rollout restart deployment/web
kubectl -n web rollout status deployment/web
```

Primero haz que el servidor acepte ambas credenciales, luego cambia los clientes, y al final revoca la anterior.

## Ejecutar una migración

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

## Mantener un nodo

```bash
kubectl drain NAME --ignore-daemonsets --delete-emptydir-data --timeout=10m
kubectl get pods -A -o wide --field-selector spec.nodeName=NAME
kubectl uncordon NAME
```

Si no termina, mira qué presupuesto lo impide:

```bash
kubectl get pdb -A
```

## Actualizar el clúster

1. Lee las notas y busca APIs retiradas.
2. Respalda etcd y prueba la restauración.
3. Primero el plano de control, una versión menor a la vez.
4. Después los nodos, con `drain`. El kubelet puede ser hasta tres versiones menores anterior al API server, nunca posterior.

```bash
kubectl get --raw /metrics | grep apiserver_requested_deprecated_apis
```

## Variantes con Kustomize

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
