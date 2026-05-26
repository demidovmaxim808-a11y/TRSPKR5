### Локальный запуск
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# или .venv\Scripts\activate  # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload

### Запуск тестов
pytest

### Запуск Docker
docker compose up --build