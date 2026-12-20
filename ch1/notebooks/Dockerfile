FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements-api.txt ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements-api.txt

COPY if_model.joblib ./
COPY pump_anomaly_api.py ./

EXPOSE 8000

CMD ["uvicorn", "pump_anomaly_api:app", "--host", "0.0.0.0", "--port", "8000"]
