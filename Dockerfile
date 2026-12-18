FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PORT=8765 DATA_DIR=/data
WORKDIR /app

COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend backend
COPY widget widget
COPY demo demo
COPY admin admin

# Secrets (AWS_BEARER_TOKEN_BEDROCK / GEMINI_API_KEY / OPENAI_API_KEY, ADMIN_KEY, SESSION_SECRET) come from the environment or a secret manager,
# never from the image.
RUN useradd -r -u 10001 sahayak && mkdir -p /data && chown sahayak /data
USER sahayak
VOLUME /data
EXPOSE 8765
WORKDIR /app/backend
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request,os;urllib.request.urlopen('http://127.0.0.1:'+os.environ.get('PORT','8765')+'/healthz')"
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
