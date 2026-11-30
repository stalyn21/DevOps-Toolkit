# SSH architecture

## How a connection works

```mermaid
sequenceDiagram
  participant C as Client
  participant S as Server
  C->>S: Version and supported algorithms
  S->>C: Version and supported algorithms
  C->>S: Key exchange
  S->>C: Key exchange, host key and signature
  Note over C: Compares the host key with known_hosts
  Note over C,S: Everything is encrypted from here
  C->>S: Public key and signature
  Note over S: Checks authorized_keys or the CA
  S->>C: Access granted
  C->>S: Channels: shell, command, SFTP, tunnel
```

A single connection carries many channels. That is why multiplexing (`ControlMaster`) can open new sessions without a new handshake.

## Bastion

```mermaid
flowchart LR
  C[Client] -->|port 22| B[Bastion]
  B -->|internal network| S1[Server 1]
  B -->|internal network| S2[Server 2]
  C -.->|end-to-end session through the bastion| S1
```

Only the bastion is reachable. With `ProxyJump` it forwards encrypted bytes: it never sees your key, your commands or your session.

| | `ProxyJump` | Agent forwarding | Copying the key to the bastion |
|---|---|---|---|
| The bastion sees the session | No | Yes | Yes |
| A compromised bastion can use your key | No | While connected | Forever |
| Recommended | **Yes** | Avoid | Never |

## Tunnels

```mermaid
flowchart LR
  subgraph L[Local: -L 5432:db:5432]
    A[localhost:5432] --> B[SSH server] --> D[db:5432]
  end
  subgraph R[Remote: -R 8080:localhost:3000]
    E[server:8080] --> F[SSH client] --> G[localhost:3000]
  end
```

| Type | Option | Use it to |
|---|---|---|
| Local | `-L` | Reach a service that only the server can see |
| Remote | `-R` | Let the server reach a service on your machine |
| Dynamic | `-D` | Get a SOCKS proxy through the server |

A tunnel bypasses the firewall between both ends. Allow only those you need, with `PermitOpen` and `PermitListen`.

## Keys or certificates

```mermaid
flowchart LR
  subgraph Keys
    K1[Person A] --> AK1[authorized_keys of each server]
    K2[Person B] --> AK1
  end
  subgraph Certificates
    P1[Person A] --> CA[CA signs for 8 hours]
    P2[Person B] --> CA
    CA --> T[Servers trust the CA]
  end
```

| | Keys | Certificates |
|---|---|---|
| Adding a server | Copy every key | Trust the CA |
| Someone leaves | Delete their key everywhere | Stop signing: access expires |
| Expiry | Optional, per line | Built in |
| Initial work | None | Protecting and operating the CA |

Keys are enough for a few people and servers. Certificates pay off when access changes often.
