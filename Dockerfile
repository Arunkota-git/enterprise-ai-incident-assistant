FROM python:3.11-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*

# Download AWS RDS certificate bundle
RUN mkdir -p /certs \
    && curl -fsSL \
       https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem \
       -o /certs/global-bundle.pem

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]