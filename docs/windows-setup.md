# Windows Dev Setup

Install `make` to use the project's Makefile on Windows.

### Install Make

```powershell
winget install GnuWin32.Make
```
_(Restart terminal after installation)_

### Makefile Commands

- `make setup` - Bootstrap env (.env, backend venv, frontend deps, pre-commit)
- `make up` - Start Docker containers (api, mongo, chromadb)
- `make down` - Stop containers
- `make build` - Build images
- `make logs` - View container logs
- `make clean` - Remove venv, node_modules, and .env
