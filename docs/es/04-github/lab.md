# Laboratorio de GitHub

## Entorno

Un contenedor sin red, con `actionlint` y `zizmor`. Los workflows se analizan, no se ejecutan: no necesitas cuenta y no se publica nada.

```bash
./lab up github
./lab shell github
```

## Ejercicios

Cada archivo de `~/work` tiene un problema. Edítalo con `vi` hasta que `exercise` lo acepte:

```bash
cd ~/work
exercise 1-injection.yml
vi 1-injection.yml
```

| Archivo | Problema |
|---|---|
| `1-injection.yml` | Un desconocido puede ejecutar comandos |
| `2-permissions.yml` | El token puede mucho más de lo que necesita |
| `3-unpinned.yml` | La action puede cambiar sin que lo notes |
| `4-untrusted-checkout.yml` | El código de un fork corre con tus secretos |
| `5-errors.yml` | Dos errores impiden que funcione |

Antes de resolver cada uno, explica **cómo lo explotarías**. El original está en `/opt/workflows`.

## Pistas

<details>
<summary>1 - 2</summary>

1. El dato debe llegar a la shell como variable: mira [inyección de comandos](security.md#inyección-de-comandos).
2. Solo necesita `contents: read`.

</details>

<details>
<summary>3 - 4 - 5</summary>

3. Usa un hash de commit completo de 40 caracteres. El proveedor es ficticio, así que aquí sirve cualquiera.
4. ¿Qué no tiene `pull_request` que sí tiene `pull_request_target`? ¿El job necesita el secreto?
5. Revisa los nombres que hacen referencia a otro job o step.

</details>

## Retos

1. Pasar el análisis no vuelve seguro un workflow. Encuentra en el ejercicio 3 una debilidad que las herramientas no reporten.
2. Ejecuta `zizmor --offline --persona=auditor` sobre tus soluciones y decide qué hallazgos corregirías.
3. Escribe desde cero un workflow con matriz, permisos mínimos y un job final con nombre fijo.

## Verificar y limpiar

Desde tu máquina:

```bash
./lab test github
./lab reset github
```

La prueba comprueba que cada original se rechace y que una solución correcta se acepte. No toca tus archivos.
