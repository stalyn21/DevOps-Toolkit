# GitHub

GitHub añade a Git colaboración, automatización y control de acceso. Un repositorio bien configurado evita errores que ninguna revisión detectaría.

1. [Conceptos](concepts.md): cuentas, permisos, tokens y Actions
2. [Arquitectura](architecture.md): del pull request a producción
3. [Comandos](commands.md): `gh` y sintaxis de workflows
4. [Buenas prácticas](best-practices.md): repositorio, pull requests y Actions
5. [Casos de uso](use-cases.md): cuenta, rama protegida, releases, OIDC
6. [Diagnóstico](troubleshooting.md): del mensaje de error a la solución
7. [Seguridad](security.md): ataques a Actions y fuga de tokens
8. [Laboratorio](lab.md): cinco workflows vulnerables o rotos

Archivos listos para copiar: [templates/github](../../../templates/github).

## Decisiones rápidas

| Pregunta | Respuesta |
|---|---|
| ¿Cómo autentico Git? | SSH con Ed25519, o `gh auth login` |
| ¿Un token para un script? | Fine-grained, un repositorio, con expiración |
| ¿Un token para Actions? | `GITHUB_TOKEN`. Si no alcanza, una GitHub App |
| ¿Desplegar en una nube? | OIDC, sin llaves guardadas |
| ¿Actions de terceros? | Fijadas a un hash de commit completo |
| ¿Código de forks? | `pull_request`, nunca `pull_request_target` |
