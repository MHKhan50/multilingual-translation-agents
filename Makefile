.PHONY: install test lint format run docker

install:
	python -m pip install -r requirements-dev.txt

test:
	python -m pytest -q

lint:
	ruff check .
	ruff format --check .

format:
	ruff check --fix .
	ruff format .

run:
	streamlit run app.py

docker:
	docker build -t multilingual-translation-agents .
	docker run --rm -p 8501:8501 multilingual-translation-agents
