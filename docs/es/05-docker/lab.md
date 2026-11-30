# Laboratorio de Docker

## Entorno

Practicar Docker dentro de un contenedor exigiría uno privilegiado o montar el socket, que equivale a root en tu máquina. Por eso este laboratorio usa **tu propio Docker**, con estos límites:

- Todo lo que crea se llama `toolkit-docker-...` y lleva etiquetas propias.
- `./lab reset docker` solo elimina recursos con esa identidad. La prueba comprueba que tus contenedores, volúmenes y redes queden igual.
- Nada es privilegiado y no se publican puertos.
- Las imágenes base y la caché de build permanecen, porque otros proyectos pueden compartirlas.

Tus soluciones se ejecutan en tu máquina: no copies código que no entiendas. Requiere `docker buildx` y Python 3.

```bash
./lab up docker
./labs/docker/exercise list
./labs/docker/exercise start big-image
```

Edita los archivos de `labs/docker/work/big-image` con tu editor, y comprueba:

```bash
./labs/docker/exercise check big-image
./labs/docker/exercise restart big-image   # descarta tus cambios
```

## Ejercicios

| Ejercicio | Problema | Nivel |
|---|---|---|
| `big-image` | Cientos de MB para un programa mínimo | Básico |
| `cache` | Cada cambio reinstala las dependencias | Básico |
| `data` | Los datos se pierden al recrear | Básico |
| `signals` | Tarda 10 segundos en detenerse | Intermedio |
| `startup` | Arranca antes que su base de datos | Intermedio |
| `network` | No llega a su base de datos | Intermedio |
| `memory` | Nunca llega a estar lista | Intermedio |
| `root` | Se ejecuta como root | Avanzado |
| `secret` | Un token queda en la imagen | Avanzado |

La verificación ejecuta tu solución y rechaza los atajos: quitar el límite de memoria, publicar la base o borrar el secreto en otra capa.

## Pistas

<details>
<summary>big-image, cache</summary>

Compila en una etapa y copia solo el resultado. En `cache`, copia primero lo que menos cambia.

</details>

<details>
<summary>signals</summary>

¿Qué proceso es el número 1? `docker top` lo muestra.

</details>

<details>
<summary>startup, network, data</summary>

`startup` necesita un healthcheck **y** la condición. Un servicio puede estar en varias redes. Los datos de PostgreSQL 17 están en `/var/lib/postgresql/data`.

</details>

<details>
<summary>memory</summary>

`docker inspect -f '{{.State.OOMKilled}}'` y el límite. ¿Cuánta memoria necesita en realidad?

</details>

<details>
<summary>root, secret</summary>

En `root`, la aplicación ya permite elegir dónde escribir. En `secret`, el archivo está en `/run/secrets/token` solo durante su `RUN`.

</details>

## Verificar y limpiar

```bash
./lab test docker
./lab reset docker
```

La prueba tarda varios minutos, resuelve todos los ejercicios con otro prefijo y no toca tus soluciones. No crees ni borres otros contenedores mientras tanto, o su comparación final fallará. `reset` elimina tus soluciones.
