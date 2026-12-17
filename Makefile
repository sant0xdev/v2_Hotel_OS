VENV = venv
PYTHON = $(VENV)/bin/python3
PIP = $(VENV)/bin/pip
UVICORN = $(VENV)/bin/uvicorn
APP_MODULE = main:app

.PHONY: setup dev run freeze clean

# Create venv, auto-detect all imports in project, and install them
setup:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip pipreqs
	$(VENV)/bin/pipreqs . --force --ignore $(VENV)
	$(PIP) install --upgrade -r requirements.txt
	$(PIP) install --upgrade argon2-cffi "fastapi[standard]"

# Run FastAPI in development mode (auto-reload on file changes)
dev:
	$(UVICORN) $(APP_MODULE) --reload

# Run FastAPI in standard/production mode
run:
	$(UVICORN) $(APP_MODULE) --host 0.0.0.0 --port 8000

# Save exact installed package versions to requirements.txt
freeze:
	$(PIP) freeze > requirements.txt

# Remove the virtual environment
clean:
	rm -rf $(VENV)
