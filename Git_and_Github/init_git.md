# Inicializar un proyecto local y conectarlo al repositorio remoto

## Pasos:

> [!NOTA]
> **Antes de comenzar este tutorial** tienes que [crearte una cuenta en Github y crear un repositorio](./cuenta_repo_github.md).
> **Si ya tienes un proyecto listo para subirlo al repositorio.** No hay necesidad de seguir estos pasos. Debido a que tienes que [crearte una cuenta y repositorio en Github](./cuenta_repo_github.md). Paras luego continuar con [subir proyecto al repositorio en Github](./existing_repo_git.md).

- Crear el directorio del repositorio
Navega a la ubicación donde deseas crear tu proyecto y ejecuta:
```bash
mkdir DevOps-Toolkit
cd DevOps-Toolkit/
```

- Crear un archivo README.md
Crea un archivo README.md para documentar tu proyecto:
```bash
touch README.md
```

- Editar el archivo README.md
Abre el archivo con tu editor de texto favorito y agrega una descripción inicial. Por ejemplo:
```markdown
# DevOps-Toolkit

DevOps-Toolkit es un repositorio integral diseñado para servir como una guía práctica y de referencia para profesionales de DevOps y operaciones en la nube. Aquí encontrarás tutoriales, buenas prácticas, configuraciones, y ejemplos de despliegue para tecnologías clave como Docker, Kubernetes, Grafana, Prometheus, y más.
```

- Inicializar un repositorio Git
Inicializa un repositorio Git vacío en el directorio actual:
```bash
git init
```

- Agregar el archivo README.md al repositorio
Usa el comando git add para agregar el archivo al área de preparación:
```bash
git add README.md
```

- Hacer el primer commit
Realiza el primer commit con un mensaje descriptivo:
```bash
git commit -m "Repo initialization"
```

- Cambiar el nombre de la rama a main
Cambia el nombre de la rama predeterminada de master a main:
```bash
git branch -M main
```

- Conectar el repositorio local con el remoto
Agrega la URL del repositorio remoto que copiaste en el Tutorial 1:
```bash
git remote add origin git@github.com:stalyn21/DevOps-Toolkit.git
```

- Subir los cambios al repositorio remoto
Sube los cambios al repositorio remoto y configura la rama main para rastrear la rama remota:
```bash
git push -u origin main
```

> [!IMPORTANTE]
> - **Configurar claves SSH:** Si usas la URL SSH, asegúrate de tener configuradas tus claves SSH. Puedes seguir esta [guía oficial de GitHub](https://docs.github.com/es/authentication/connecting-to-github-with-ssh/generating-a-new-ssh-key-and-adding-it-to-the-ssh-agent) o puede seguir [este tutorial](./ssh_key.md).
> - **Verificar el estado del repositorio:** Usa git status para verificar qué archivos están en el área de preparación antes de hacer un commit.
> - **Mensajes de commit claros:** Siempre utiliza mensajes descriptivos para facilitar el seguimiento de los cambios.
> - **Documentación inicial:** Es una buena práctica incluir un archivo README.md desde el inicio para describir el propósito del proyecto.
