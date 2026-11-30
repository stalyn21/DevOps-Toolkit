# Git

Git registra la historia de un proyecto como un grafo de commits. Entender ese grafo convierte un "perdí mi trabajo" en una recuperación de dos minutos.

1. [Conceptos](concepts.md): objetos, referencias y las tres áreas
2. [Arquitectura](architecture.md): merge, rebase y estrategias de ramas
3. [Comandos](commands.md): referencia para el día a día
4. [Buenas prácticas](best-practices.md): commits, ramas y configuración
5. [Casos de uso](use-cases.md): primer repositorio, recuperación, bisect, worktrees, respaldos
6. [Diagnóstico](troubleshooting.md): del mensaje de error a la solución
7. [Seguridad](security.md): firmas, secretos en el historial y hooks
8. [Laboratorio](lab.md): nueve repositorios rotos para reparar

## Decisiones rápidas

| Pregunta | Respuesta |
|---|---|
| ¿Deshacer un commit publicado? | `git revert` |
| ¿Deshacer un commit local? | `git reset --soft HEAD~1` |
| ¿Perdí un commit? | `git reflog` |
| ¿Reescribir una rama compartida? | No. Si se acuerda, `--force-with-lease` |
| ¿Merge o rebase? | Rebase en tu trabajo, merge en el compartido |
| ¿Publiqué un secreto? | Primero revócalo, después limpia el historial |
