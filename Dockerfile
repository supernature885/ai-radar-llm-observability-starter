FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY collector ./collector
COPY sdk ./sdk
COPY pyproject.toml ./
RUN pip install --no-cache-dir .

EXPOSE 8010

CMD ["uvicorn", "collector.main:app", "--host", "0.0.0.0", "--port", "8010"]
