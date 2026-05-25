.PHONY: setup up down build logs clean

# Bootstrap the local development environment
setup:
	@echo "Setting up local development environment..."
	@echo "Copying .env.example to .env..."
	@if not exist .env copy .env.example .env
	@echo "Setting up backend venv..."
	@cd backend && python -m venv .venv
	@echo "To install backend dependencies run: cd backend && .\.venv\Scripts\activate && pip install -r requirements-dev.txt"
	@echo "Setting up frontend dependencies..."
	@cd frontend && npm install
	@echo "Initializing pre-commit..."
	@pre-commit install
	@echo "Setup complete! Run 'make up' to start the containers."

# Start the docker containers
up:
	docker-compose up -d

# Stop the docker containers
down:
	docker-compose down

# Build the docker containers
build:
	docker-compose build

# View logs for all containers
logs:
	docker-compose logs -f

# Clean up virtual environments and temporary files
clean:
	@echo "Cleaning up..."
	@if exist backend\.venv rmdir /s /q backend\.venv
	@if exist frontend\node_modules rmdir /s /q frontend\node_modules
	@if exist .env del /q .env
	@echo "Clean complete."
