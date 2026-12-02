# Diagnóstico de Kubernetes y Helm

## Método

```mermaid
flowchart TD
A{¿El pod tiene nodo?} -->|no| P[Pending: describe]
A -->|sí| B{¿El contenedor inicia?}
B -->|no| I[Imagen, configuración, volumen]
B -->|sí| C{¿Sigue en ejecución?}
C -->|no| L[logs --previous, código de salida]
C -->|sí| D{¿Está listo?}
D -->|no| R[readiness]
D -->|sí| E{¿El Service tiene endpoints?}
E -->|no| S[selector, puerto]
E -->|sí| N[NetworkPolicy, DNS, Ingress]
```

```bash
kubectl get pods -o wide
kubectl describe pod NAME
kubectl logs NAME --previous
kubectl get events --sort-by=.lastTimestamp
```

Los eventos se conservan cerca de una hora: míralos primero.

## Pending

| Evento | Causa |
|---|---|
| `Insufficient cpu` / `memory` | Requests mayores que lo libre en cada nodo |
| `untolerated taint` | Falta una tolerancia |
| `didn't match node affinity/selector` | Ningún nodo tiene esa etiqueta |
| `unbound immediate PersistentVolumeClaims` | StorageClass equivocada, o sin aprovisionador |
| Sin eventos | El scheduler no corre, o se pidió otro |

```bash
kubectl describe node NAME
kubectl get storageclass
kubectl describe pvc NAME
```

## No hay pods

El ReplicaSet no puede crearlos: cuota, admisión o Pod Security. El Deployment solo dice que no progresa:

```bash
kubectl describe replicaset -l app=web
kubectl get resourcequota
```

## ImagePullBackOff

```bash
kubectl describe pod NAME
kubectl get pod NAME -o jsonpath='{.spec.containers[*].image}'
```

Nombre o etiqueta equivocados, registro privado sin `imagePullSecrets`, otra arquitectura, o límite de descargas. En kind, una imagen local se carga con `kind load docker-image`, y no debe usar `imagePullPolicy: Always`.

## CreateContainerConfigError

No existe un ConfigMap o Secret referenciado, o una de sus claves:

```bash
kubectl describe pod NAME
kubectl get configmap settings -o jsonpath='{.data}'
```

## CrashLoopBackOff

No es una causa, sino la espera entre reinicios. Busca por qué terminó:

```bash
kubectl logs NAME --previous
kubectl get pod NAME -o jsonpath='{.status.containerStatuses[0].lastState.terminated}'
```

| Código | Significado habitual |
|---|---|
| 0 | Terminó: un servicio debe quedar en primer plano |
| 1 | Error de la aplicación: lee sus registros |
| 126, 127 | Sin permiso de ejecución, o el comando no existe |
| 137 | `SIGKILL`: memoria, liveness fallido o gracia agotada |
| 139 | Acceso inválido a memoria |
| 143 | `SIGTERM`: se le pidió detenerse |

## OOMKilled

```bash
kubectl get pod NAME -o jsonpath='{.status.containerStatuses[0].lastState.terminated.reason}'
kubectl top pod NAME --containers
```

Mide antes de subir el límite: una fuga solo tarda más. Un `emptyDir` con `medium: Memory` también cuenta.

## Se reinicia sin error

`Liveness probe failed` en los eventos: demasiado estricto, o la aplicación arranca lento. Añade `startupProbe` en lugar de quitarlo.

## El Service no responde

```bash
kubectl get endpointslices -l kubernetes.io/service-name=web
kubectl get pods --show-labels
kubectl get service web -o jsonpath='{.spec.selector} {.spec.ports}'
kubectl run client --rm -it --restart=Never --image=busybox:1.38 -- wget -qO- -T 3 http://web
```

- Sin endpoints: el selector no coincide, o ningún pod está listo.
- Con endpoints, pero rechaza: `targetPort` equivocado, o la aplicación escucha en `127.0.0.1`.
- No resuelve: CoreDNS, o falta el namespace en el nombre.
- Tiempo agotado: NetworkPolicy. Recuerda permitir DNS si restringes la salida.

## Forbidden

```bash
kubectl auth can-i get pods --as=system:serviceaccount:app:reader -n app -v=6
kubectl get rolebinding -n app -o yaml
```

Errores habituales: `apiGroups` (los pods están en `""`, los deployments en `apps`), nombres de recurso en singular, o el namespace del subject.

## Rollout bloqueado

```bash
kubectl rollout status deployment/web
kubectl get replicasets -l app=web
kubectl describe deployment web
```

Con `maxUnavailable: 0` la versión anterior sigue atendiendo. Primero revierte y después investiga.

## Namespace o pod bloqueado en Terminating

Un finalizer espera a un controlador que no responde:

```bash
kubectl get namespace app -o jsonpath='{.status.conditions}'
kubectl api-resources --verbs=list --namespaced -o name | xargs -n 1 kubectl get -n app --ignore-not-found --show-kind
kubectl get apiservices
```

Corrige el controlador. Quitar el finalizer a mano puede dejar recursos huérfanos fuera del clúster. Forzar el borrado de un pod de StatefulSet puede crear dos escritores.

## Node NotReady

```bash
kubectl describe node NAME
kubectl get lease -n kube-node-lease
```

En el nodo: `systemctl status kubelet`, `journalctl -u kubelet`, disco, memoria y certificados.

## Errores de Helm

| Mensaje | Solución |
|---|---|
| `another operation is in progress` | Confirma que nadie despliega, y revierte |
| `cannot be imported into the current release` | El objeto existe y no es de Helm: bórralo o adóptalo |
| `field is immutable` | Cambió un selector o claim: recréalo con un plan |
| `YAML parse error` | Indentación: `helm template --debug` |
| `values don't meet the specifications of the schema` | Lee la ruta que indica |
