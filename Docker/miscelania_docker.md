# Miscelania Docker

## Contenido

- [Comandos para inspeccionar deploys]()
- [Recomendaciones para inspecionar deploys]()

## Comandos para inspeccionar deploys

### Paso 1: Identificar los contenedores en ejecución
Lo primero es ver qué contenedores están corriendo. Esto te da un panorama general de los servicios desplegados y sus nombres o IDs. Ejecuta:

```bash
docker ps
```
Esta lista te mostrará columnas como ID del contenedor, imagen, comando, tiempo de ejecución, puerto y nombre. Anota aquellos contenedores que sean relevantes para el deploy que deseas inspeccionar.

## Paso 2: Revisar la configuración de cada contenedor
Para cada contenedor identificado en el paso anterior, necesitas conocer cómo fue configurado. Usa el comando docker inspect para obtener detalles completos sobre el contenedor, incluyendo sus variables de entorno, volumenes, mapeo de puertos y red:

```bash
docker inspect <container_id_o_nombre>
```
Revisa la salida JSON en busca de secciones como "Config", "HostConfig", "Mounts" y "NetworkSettings". Puedes utilizar herramientas como jq para formatear la salida y facilitar su lectura.

### Paso 3: Visualizar los logs de los contenedores
Los logs son fundamentales para entender el comportamiento de la aplicación en tiempo real o detectar errores en el deploy. Usa:

```bash
docker logs <container_id_o_nombre>
```
Si el contenedor genera muchos logs, considera usar opciones como --tail o --since para filtrar el output. Esto te ayudará a detectar mensajes de error o advertencias que puedan indicar problemas de configuración o dependencias.

### Paso 4: Revisar el entorno de red
El deploy en Docker puede involucrar varios contenedores comunicándose en una red común. Verifica las redes disponibles y analiza la configuración de la red específica del deploy:

```bash
docker network ls
```
Luego, inspecciona la red en la que se comunican los contenedores con:

```bash
docker network inspect <nombre_de_la_red>
```
Observa cuáles contenedores están conectados a cada red, la configuración de subredes y cualquier configuración especial.

### Paso 5: Verificar volúmenes y persistencia de datos
Las aplicaciones desplegadas en Docker a menudo usan volúmenes para almacenar datos persistentes. Lista los volúmenes existentes con:

```bash
docker volume ls
```
Para cada volumen relevante, inspecciónalo con:

```bash
docker volume inspect <nombre_del_volumen>
```
Esto te permitirá confirmar qué rutas en el host se están mapeando y si existen datos críticos o configuraciones que se carguen desde allí.

### Paso 6: Revisar la imagen y su versión
Conocer la imagen exacta y su versión es importante para entender cómo se construyó el contenedor. Puedes ver la imagen utilizada en la salida de docker ps o bien listarla con:

```bash
docker images
```
Verifica etiquetas y fechas de creación para asegurarte de estar inspeccionando la versión correcta.

### Paso 7: Inspeccionar archivos y scripts de despliegue
Además de comandos en tiempo real, es fundamental revisar la documentación interna o los archivos de configuración. Busca archivos como Dockerfile, docker-compose.yml, o scripts de despliegue que hayan quedado en el repositorio. Estos archivos te darán pistas sobre:

- Cómo se construyó la imagen.
- Variables de entorno utilizadas.
- Dependencias y servicios relacionados.
- Estrategia de despliegue (por ejemplo, si se usó Docker Compose).

Si el proyecto se encuentra en un repositorio, revisa los commits y la documentación que pueda haber dejado el equipo anterior.

### Paso 8: Monitorear el rendimiento y consumo de recursos
Para analizar el comportamiento en producción, puedes usar el comando docker stats que permite ver el consumo en tiempo real de CPU, memoria, red y disco de los contenedores:

```bash
docker stats
```
Este comando es útil para identificar contenedores con posibles cuellos de botella o consumos inusuales.

## Recomendaciones para inspeccionar deploys 

> [!TIP]
> - Documenta tus hallazgos: Conforme revisas cada contenedor y componente, genera notas o diagramas que te ayuden a entender la relación entre ellos. Esto es especialmente útil si la documentación previa es nula.
> - Utiliza etiquetas y nombres descriptivos: Si encuentras contenedores con nombres genéricos o descripciones vagas, establece un sistema de nomenclatura que te permita identificarlos fácilmente en futuras inspecciones.
> - Consulta con el equipo: Si hay aspectos del deploy que no quedan claros, recurre a compañeros o a la documentación de los frameworks involucrados. Muchas veces, algunos detalles se sobreentienden pero valen la pena ser confirmados.
> - Explora herramientas adicionales: Herramientas como Portainer o incluso soluciones de monitoreo (Prometheus, Grafana) pueden ofrecer vistas gráficas que simplifiquen la inspección de múltiples contenedores.


