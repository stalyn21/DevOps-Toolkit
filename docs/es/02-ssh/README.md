# SSH

SSH ofrece un canal cifrado y autenticado hacia otra máquina. Por él viajan terminales remotas, copias de archivos, operaciones de Git y túneles.

1. [Conceptos](concepts.md): llaves, algoritmos, verificación de hosts y certificados
2. [Arquitectura](architecture.md): cómo funciona una conexión, bastiones y túneles
3. [Comandos](commands.md): referencia para el día a día
4. [Buenas prácticas](best-practices.md): recomendaciones y sus motivos
5. [Casos de uso](use-cases.md): dos cuentas de GitHub, bastión, deploy keys, rotación
6. [Diagnóstico](troubleshooting.md): del mensaje de error a la solución
7. [Seguridad](security.md): hardening del servidor, certificados y respuesta a incidentes
8. [Laboratorio](lab.md): practica todo sin tocar tu máquina

## Decisiones rápidas

| Pregunta | Respuesta |
|---|---|
| ¿Qué llave creo? | Ed25519 |
| ¿Cuándo RSA? | Solo si el otro lado no admite Ed25519. Usa 4096 bits |
| ¿Passphrase? | Sí para personas. La automatización usa llaves restringidas sin ella |
| ¿Una llave para todo? | No: una por dispositivo y una por tarea automatizada |
| ¿Saltar por un servidor? | `ProxyJump`, no reenvío del agente |
| ¿Muchas personas o servidores? | Certificados de corta duración |
