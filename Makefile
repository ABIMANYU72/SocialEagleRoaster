.PHONY: dev run migrate shell lint test docker-up docker-down

dev:
	uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

run:
	python run.py

migrate:
	alembic upgrade head

revision:
	alembic revision --autogenerate -m "$(msg)"

shell:
	python -c "from app.core.database import SessionLocal; db = SessionLocal(); print('DB connected')"

lint:
	ruff check app/ --fix

test:
	pytest tests/ -v --cov=app --cov-report=term-missing

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-dev:
	docker-compose -f docker-compose.dev.yml up

logs:
	tail -f logs/app/app.log

setup:
	pip install -r requirements.txt
	cp .env.example .env
	@echo "Edit .env with your credentials, then run: make migrate && make dev"
