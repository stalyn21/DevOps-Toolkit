# Conceptos de seguridad

## Riesgo

| Término | Significado |
|---|---|
| Activo | Lo que tiene valor: datos, disponibilidad, reputación |
| Amenaza | Lo que puede dañarlo |
| Vulnerabilidad | La debilidad que lo permite |
| Riesgo | Probabilidad × impacto |
| Control | Lo que lo reduce: previene, detecta o corrige |

Un riesgo se mitiga, se transfiere, se elimina o **lo acepta alguien con nombre y fecha**. Ignorarlo no es una decisión.

## Principios

- **Mínimo privilegio:** solo lo necesario, solo mientras sea necesario.
- **Defensa en profundidad:** ningún control es el único.
- **Seguro por defecto:** la opción insegura hay que pedirla.
- **Fallar cerrado:** si no se puede verificar, se niega.
- **No confiar en la red:** cada petición se autentica y autoriza.
- **Superficie pequeña:** lo que no existe no se ataca.

## Autenticación y autorización

Autenticar es saber **quién** es; autorizar, **qué puede hacer**. La falla más frecuente de la web es la segunda: verificar que hay sesión, pero no que el pedido pertenece a ese usuario.

```text
GET /orders/1017    con la sesión de quien es dueño del 1016
```

## Hash, MAC, firma, cifrado

| Primitiva | Garantiza | Clave | Ejemplo |
|---|---|---|---|
| Hash | Integridad, si ya confías en el hash | Ninguna | SHA-256 |
| MAC | Integridad y origen, entre quienes comparten la clave | Compartida | HMAC-SHA-256 |
| Firma | Integridad y origen, ante cualquiera | Privada y pública | Ed25519 |
| Cifrado autenticado | Confidencialidad e integridad | Compartida | AES-GCM, ChaCha20-Poly1305 |
| Derivación de contraseña | Que probar sea lento | Sal | Argon2id, scrypt |

base64 y hexadecimal **no** son cifrado: cualquiera los revierte. Un checksum publicado junto al archivo solo detecta accidentes: quien cambia el archivo cambia el checksum.

## Cifrado por sobre

Una clave de datos cifra el contenido, y esa clave se cifra para cada persona:

```mermaid
flowchart LR
D[Contenido] -->|clave de datos| C[Contenido cifrado]
K[Clave de datos] -->|pública de Ana| A[Copia para Ana]
K -->|pública del CI| B[Copia para el CI]
```

Quitar a una persona no basta: pudo conservar la clave de datos. Hay que **rotarla**, y cambiar los secretos que conocía.

## TLS

Un certificado une un nombre con una clave pública, y una autoridad lo firma. El cliente comprueba: la cadena hasta una autoridad en la que confía, el nombre en `subjectAltName` (el CN se ignora), las fechas, el uso (`serverAuth`), y que el servidor tenga la clave privada.

En **mTLS**, el servidor también pide un certificado al cliente.

## Tokens

Un JWT está firmado, no cifrado: cualquiera lee su contenido. Verificarlo es: algoritmo esperado (**no** el que dice el token), firma, `exp`, `nbf`, `iss` y `aud`. Es difícil de revocar, así que debe durar minutos.

## Cadena de suministro

Tu software es tu código más el de miles de desconocidos, más las máquinas que lo construyen.

| Ataque | Control |
|---|---|
| Versión maliciosa de un paquete conocido | Lockfile con hashes, esperar unos días |
| Nombre parecido a uno conocido (typosquatting) | Revisar dependencias nuevas |
| Paquete público con el nombre de uno privado (dependency confusion) | Un solo índice, espacios de nombres reservados |
| Tag de una action que se mueve | Fijar a un commit |
| Construcción comprometida | Máquinas efímeras, procedencia |
| Imagen reemplazada | Firma y digest |

| Pieza | Dice |
|---|---|
| SBOM | De qué está hecho |
| Procedencia (SLSA) | Quién lo construyó, de qué commit y cómo |
| Firma | Que es lo que yo publiqué |
| VEX | Qué vulnerabilidades no lo afectan, y por qué |

Ninguna sirve si **nadie la verifica** antes de desplegar.

## Priorizar vulnerabilidades

| Señal | Dice |
|---|---|
| CVSS | Qué tan grave sería, en general |
| EPSS | Probabilidad de que se explote en 30 días |
| KEV | Ya se está explotando |
| Alcanzabilidad | Si tu código llega a usarla |
| Exposición | Si alguien de fuera llega hasta ahí |

Primero: en KEV y expuesta. `under_investigation` en un VEX significa afectado hasta que se demuestre lo contrario.
