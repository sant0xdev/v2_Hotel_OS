VENV = venv
PYTHON = $(VENV)/bin/python3
PIP = $(VENV)/bin/pip
UVICORN = $(VENV)/bin/uvicorn
PYTEST = $(VENV)/bin/pytest
APP_MODULE = main:app
DB_PATH = data/hotel.db
SCHEMA_PATH = data/schema.sql

.PHONY: setup setup-dev init-db dev run test lock clean

# Create venv and install runtime dependencies (no pipreqs!)
setup:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

# Install runtime + test dependencies
setup-dev:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements-dev.txt

# Initialize SQLite database from schema.sql
init-db:
	$(PYTHON) -c "import pathlib, sqlite3; conn = sqlite3.connect('$(DB_PATH)'); conn.executescript(pathlib.Path('$(SCHEMA_PATH)').read_text()); conn.close(); print('Initialized $(DB_PATH)')"

# Run FastAPI in development mode (auto-reload)
dev:
	$(UVICORN) $(APP_MODULE) --reload --host 127.0.0.1 --port 8000

# Run FastAPI in production-like mode
run:
	$(UVICORN) $(APP_MODULE) --host 0.0.0.0 --port 8000

# Run automated API tests
test:
	$(PYTEST) -v

# Save exact transitive versions to a separate lockfile (don't overwrite requirements.txt)
lock:
	$(PIP) freeze > requirements.lock

# Remove venv and bytecode caches
clean:
	rm -rf $(VENV) __pycache__ routers/__pycache__ .pytest_cache