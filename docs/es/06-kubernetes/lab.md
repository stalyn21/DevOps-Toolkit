# Laboratorio de Kubernetes y Helm

## Entorno

Un clúster de un nodo creado con [kind](https://kind.sigs.k8s.io), dentro de tu Docker. Requiere `kind`, `kubectl`, `helm` 4 y `jq`, unos 2 GB de memoria e internet para descargar imágenes.

- Su kubeconfig y las cachés de `kubectl` y `helm` están en `labs/kubernetes/work`. Tu `~/.kube` no se lee ni se modifica.
- **El nodo es un contenedor privilegiado**, porque así funciona kind. Los demás laboratorios no lo necesitan. Su API solo escucha en `127.0.0.1`.
- `reset` borra solo el clúster que creó.

```bash
./lab up kubernetes
./lab shell kubernetes
```

En esa terminal `kubectl` y `helm` apuntan al laboratorio:

```bash
exercise list
exercise start service
cd service                                   # estás en labs/kubernetes/work
kubectl -n lab-service get pods,services,endpointslices
kubectl -n lab-service apply -f app.yaml     # después de editarlo
exercise check service
exercise restart service                     # descarta tu intento
```

## Ejercicios

| Ejercicio | Problema | Nivel |
|---|---|---|
| `image` | No se puede descargar la imagen | Básico |
| `crash` | Se reinicia una y otra vez | Básico |
| `service` | Los pods funcionan, el servicio no | Básico |
| `pending` | Nunca obtiene un nodo | Básico |
| `oom` | Muere por memoria | Intermedio |
| `probe` | Reiniciado antes de terminar de arrancar | Intermedio |
| `rollout` | Una versión defectuosa no termina de desplegarse | Intermedio |
| `storage` | Un disco que no existe | Intermedio |
| `disruption` | No se puede vaciar el nodo | Intermedio |
| `helm-release` | Un upgrade fallido | Intermedio |
| `rbac` | Permisos mínimos | Avanzado |
| `network` | Solo una aplicación llega a la base | Avanzado |
| `security` | Pods rechazados por el nivel de seguridad | Avanzado |
| `helm-chart` | Un chart con varios defectos | Avanzado |

La verificación mira el comportamiento real, y rechaza los atajos que harían daño: quitar límites o probes, conceder `admin`, borrar la política o desinstalar el release.

## Aplicaciones reales

Se construyen desde sus repositorios públicos, en una versión fija, y se despliegan con el chart de `templates/helm/app` en namespaces con nivel `restricted`:

```bash
app up web-server
app up ml-serving-api
kubectl -n lab-web-server get all
kubectl -n lab-web-server port-forward service/web-server 8080:80
```

```mermaid
flowchart LR
  C[port-forward] --> W[web-server x2] -->|NetworkPolicy| M[(MongoDB)]
D[port-forward] --> A[ml-serving-api] --> V[(Modelos)]
```

Para probar:

- Borra un pod mientras envías peticiones.
- Despliega una etiqueta que no existe y observa `--rollback-on-failure`.
- Intenta llegar a MongoDB desde otro pod.
- Borra el pod de `ml-serving-api` y comprueba que no entrena de nuevo.

```bash
app down web-server
app down ml-serving-api
```

## Pistas

<details>
<summary>image, crash, pending, oom</summary>

`kubectl describe pod` y `kubectl logs --previous`. En `crash`, compara las claves del ConfigMap. En `oom`, el programa maneja 80 MB.

</details>

<details>
<summary>service, network</summary>

`kubectl get endpointslices`, y compara etiquetas, selectores **y** puertos.

</details>

<details>
<summary>probe, rollout, disruption</summary>

Mira [probes](concepts.md#probes). Un rollout tiene historia. Un presupuesto necesita más copias que las que protege.

</details>

<details>
<summary>storage</summary>

`kubectl get storageclass`. La clase de un claim no se puede cambiar: hay que crearlo de nuevo.

</details>

<details>
<summary>rbac, security</summary>

`kubectl auth can-i`, y [Pod Security](security.md#pod-security). En `rbac` hay tres errores.

</details>

<details>
<summary>helm-release, helm-chart</summary>

`helm history`. Para el chart, `helm lint` y `helm template`; después instálalo dos veces y cambia el saludo.

</details>

## Verificar y limpiar

Desde tu máquina:

```bash
./lab test kubernetes
./lab down kubernetes                        # detiene el clúster, conservándolo
./lab reset kubernetes                       # lo elimina, y tus soluciones
```

La prueba es larga, usa otros namespaces y no toca tus soluciones. Las imágenes `kindest/node`, `toolkit-web-server` y `toolkit-ml-serving-api` permanecen en tu Docker.
