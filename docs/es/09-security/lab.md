# Laboratorio de seguridad

## Entorno

Un contenedor con las herramientas, **sin acceso a internet**: nada de lo que se practica aquí puede salir. Los programas vulnerables son tuyos, y los ataca la verificación; no pruebes estos ataques en sistemas que no son tuyos.

```bash
./lab up security
./lab shell security
```

```bash
exercise list
exercise start injection
cd ~/work/injection
nano shop.py
exercise check injection
exercise restart injection                   # descarta tu intento
```

| Herramienta | Versión |
|---|---|
| gitleaks | 8.30.1 |
| syft | 1.57.2 |
| cosign | 3.1.6 |
| sops | 3.13.3 |
| age | 1.4.0 |
| zizmor | 1.33.1 |
| registry (distribution) | 3.1.2 |

Se descargan al construir la imagen y se verifican por checksum.

## Ejercicios

| Ejercicio | Problema | Nivel |
|---|---|---|
| `injection` | SQL, comandos y rutas | Básico |
| `secrets` | Un escáner que no ve tus tokens | Básico |
| `dependencies` | Cualquiera puede reemplazar una dependencia | Básico |
| `advisories` | ¿Qué avisos te afectan de verdad? | Básico |
| `passwords` | Contraseñas en SHA-256 | Intermedio |
| `workflow` | Un CI que entrega sus secretos a desconocidos | Intermedio |
| `certificate` | Certificados que nadie acepta | Intermedio |
| `token` | Tokens falsificados | Avanzado |
| `ssrf` | Llegar a la red interna mediante una URL | Avanzado |
| `encryption` | Alguien dejó el equipo | Avanzado |
| `signature` | Desplegar solo lo firmado | Avanzado |

La verificación ataca tu solución con decenas de casos: están los que casi todas las correcciones olvidan. También comprueba que el uso legítimo siga funcionando.

## Pistas

<details>
<summary>injection</summary>

Los parámetros no sirven para nombres de columnas. En `LIKE`, `%` y `_` son comodines: mira `ESCAPE`. `Path.resolve()` sigue enlaces, e `is_relative_to` compara por componentes.

</details>

<details>
<summary>passwords</summary>

`hashlib.scrypt` está en la biblioteca estándar. Los valores antiguos tienen 64 caracteres hexadecimales: reconócelos.

</details>

<details>
<summary>token</summary>

Decide tú el algoritmo. Primero verifica la firma, y solo después lee el contenido. `aud` puede ser un texto o una lista: ¿qué pasa con `in` en cada caso?

</details>

<details>
<summary>ssrf</summary>

`urllib.parse.urlsplit` e `ipaddress`. Lo que no es `is_global` no es público; una IPv4 puede viajar dentro de una IPv6.

</details>

<details>
<summary>secrets</summary>

`[extend] useDefault = true`, `\b`, y un `[[rules.allowlists]]` con `regexTarget = "secret"`.

</details>

<details>
<summary>dependencies, advisories</summary>

`pip hash wheels/*`. En los avisos, `introduced` se incluye y `fixed` no.

</details>

<details>
<summary>workflow</summary>

Ejecuta `zizmor --offline .github/workflows/ci.yml` y corrige un hallazgo a la vez. Sirve cualquier commit de 40 caracteres: el laboratorio no tiene internet para comprobarlo.

</details>

<details>
<summary>encryption</summary>

`updatekeys` cambia quién puede leer, `rotate` cambia la clave de datos, y ninguno cambia qué campos se cifran.

</details>

<details>
<summary>certificate</summary>

`-addext` para la autoridad y `-extfile` para el servidor. `umask` antes de crear las claves.

</details>

<details>
<summary>signature</summary>

Comprueba la referencia con una expresión regular completa (`^...$`) antes de llamar a cosign. `-a` exige una anotación.

</details>

## Verificar y limpiar

Desde tu máquina:

```bash
./lab test security
./lab reset security
```

La prueba inicia una segunda copia del laboratorio, así que no toca tu trabajo, y tarda unos minutos. `reset` elimina tu trabajo.
