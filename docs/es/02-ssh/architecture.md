# Arquitectura de SSH

## Cómo funciona una conexión

```mermaid
sequenceDiagram
  participant C as Cliente
  participant S as Servidor
  C->>S: Versión y algoritmos admitidos
  S->>C: Versión y algoritmos admitidos
  C->>S: Intercambio de llaves
  S->>C: Intercambio, host key y firma
  Note over C: Compara la host key con known_hosts
  Note over C,S: Desde aquí todo va cifrado
  C->>S: Llave pública y firma
  Note over S: Revisa authorized_keys o la CA
  S->>C: Acceso concedido
  C->>S: Canales: shell, comando, SFTP, túnel
```

Una sola conexión transporta muchos canales. Por eso la multiplexación (`ControlMaster`) abre sesiones nuevas sin repetir la negociación.

## Bastión

```mermaid
flowchart LR
  C[Cliente] -->|puerto 22| B[Bastión]
  B -->|red interna| S1[Servidor 1]
  B -->|red interna| S2[Servidor 2]
  C -.->|sesión de extremo a extremo a través del bastión| S1
```

Solo el bastión es accesible. Con `ProxyJump` reenvía bytes cifrados: nunca ve tu llave, tus comandos ni tu sesión.

| | `ProxyJump` | Reenvío del agente | Copiar la llave al bastión |
|---|---|---|---|
| El bastión ve la sesión | No | Sí | Sí |
| Un bastión comprometido puede usar tu llave | No | Mientras estés conectado | Para siempre |
| Recomendado | **Sí** | Evítalo | Nunca |

## Túneles

```mermaid
flowchart LR
  subgraph L[Local: -L 5432:db:5432]
    A[localhost:5432] --> B[Servidor SSH] --> D[db:5432]
  end
  subgraph R[Remoto: -R 8080:localhost:3000]
    E[servidor:8080] --> F[Cliente SSH] --> G[localhost:3000]
  end
```

| Tipo | Opción | Úsalo para |
|---|---|---|
| Local | `-L` | Llegar a un servicio que solo ve el servidor |
| Remoto | `-R` | Que el servidor llegue a un servicio de tu máquina |
| Dinámico | `-D` | Tener un proxy SOCKS a través del servidor |

Un túnel evita el firewall que hay entre ambos extremos. Permite solo los necesarios, con `PermitOpen` y `PermitListen`.

## Llaves o certificados

```mermaid
flowchart LR
  subgraph Llaves
    K1[Persona A] --> AK1[authorized_keys de cada servidor]
    K2[Persona B] --> AK1
  end
  subgraph Certificados
    P1[Persona A] --> CA[La CA firma por 8 horas]
    P2[Persona B] --> CA
    CA --> T[Los servidores confían en la CA]
  end
```

| | Llaves | Certificados |
|---|---|---|
| Agregar un servidor | Copiar todas las llaves | Confiar en la CA |
| Alguien se va | Borrar su llave en todas partes | Dejar de firmar: el acceso expira |
| Expiración | Opcional, por línea | Incluida |
| Trabajo inicial | Ninguno | Proteger y operar la CA |

Las llaves bastan para pocas personas y servidores. Los certificados compensan cuando el acceso cambia a menudo.
