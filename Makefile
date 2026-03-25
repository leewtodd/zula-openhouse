.PHONY: dev build test deploy init-db seed

# Start both servers for development
dev:
	@echo "Starting Flask backend on :8001..."
	@cd server && FLASK_ENV=development python3 -m flask --app app run --port 8001 &
	@echo "Starting Vite dev server on :5173..."
	@cd client && npm run dev

# Build frontend for production
build:
	@cd client && npm run build

# Run all tests
test:
	@python3 -m pytest tests/ -v

# Initialize/reset database
init-db:
	@cd server && python3 -c "from db import init_db; init_db()"

# Seed demo data
seed:
	@cd server && python3 seed.py
