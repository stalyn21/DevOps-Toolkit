# Seguridad

La seguridad no es una fase final ni una herramienta: es decidir qué puede salir mal, hacerlo difícil y enterarse pronto cuando ocurre. Cada guía de este manual tiene su página de seguridad; esta cubre lo que comparten: código, secretos, dependencias y cadena de suministro.

1. [Conceptos](concepts.md): riesgo, autenticación, criptografía y cadena de suministro
2. [Arquitectura](architecture.md): modelo de amenazas, defensa en profundidad y pipeline seguro
3. [Comandos](commands.md): gitleaks, syft, cosign, sops, OpenSSL y más
4. [Buenas prácticas](best-practices.md): código, secretos, dependencias y pipeline
5. [Casos de uso](use-cases.md): firmar una versión, rotar un secreto, evaluar un aviso
6. [Diagnóstico](troubleshooting.md): del mensaje de error a la solución
7. [Seguridad](security.md): asegurar el pipeline, y responder a un incidente
8. [Laboratorio](lab.md): once vulnerabilidades para reparar, sin internet

## Decisiones rápidas

| Pregunta | Respuesta |
|---|---|
| ¿Se publicó un secreto? | **Primero** revócalo, después limpia |
| ¿Cómo se guardan contraseñas? | Argon2id o scrypt, con sal. Nunca SHA-256 |
| ¿Validar o escapar? | Parámetros y APIs tipadas; validar no las sustituye |
| ¿Cifrar o firmar? | Cifrar oculta; firmar prueba quién y que no cambió |
| ¿Desplegar por tag o digest? | Digest: un tag puede cambiar |
| ¿Actualizar de inmediato? | Las correcciones de seguridad sí. El resto, tras unos días |
| ¿CVSS 9.8 significa urgente? | Solo si te afecta: expuesto, alcanzable, explotado |
| ¿Criptografía propia? | No |
