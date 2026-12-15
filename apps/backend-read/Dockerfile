FROM python:3.12-slim

WORKDIR /app

# Dépendances d'abord : la couche est mise en cache tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .

# On ne tourne pas en root : bonne pratique de base, et exigée par beaucoup de clusters
RUN useradd -u 10001 -m appuser
USER 10001

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
