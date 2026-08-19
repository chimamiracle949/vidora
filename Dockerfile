# Vidora -- single container image (Flask + gunicorn), ffmpeg baked in for the
# in-container media conversion. The same image runs under docker-compose locally
# and on Azure Container Apps.
FROM python:3.12-slim

# ffmpeg/ffprobe for thumbnail + duration extraction
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
# gthread workers: the request thread can block on ffmpeg / blob upload while
# other threads keep serving. Container Apps scales out by adding replicas.
CMD ["gunicorn", "-w", "2", "-k", "gthread", "--threads", "4", \
     "--timeout", "180", "-b", "0.0.0.0:8000", "wsgi:app"]
