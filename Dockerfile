# Studio pédagogique Mind Impact : image serveur (VPS Linux)
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    STUDIO_HOST=0.0.0.0 STUDIO_PORT=8765 STUDIO_DATA_DIR=/data
# LibreOffice : PDF des PowerPoint ; polices : rendu correct des documents
RUN apt-get update && apt-get install -y --no-install-recommends \
      libreoffice-impress fonts-dejavu fonts-liberation \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
VOLUME ["/data"]
EXPOSE 8765
CMD ["python", "run.py", "--no-browser"]
