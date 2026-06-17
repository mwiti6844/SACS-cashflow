# Starting point — verify locally with `docker build` before relying on this for a
# real deploy. WeasyPrint's exact required packages have shifted slightly across
# versions and base images; if the build fails, check the current list at
# https://doc.courtbouillon.org/weasyprint/stable/first_steps.html rather than
# guessing at substitutions.

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    libharfbuzz-subset0 \
    libcairo2 \
    libgdk-pixbuf-2.0-0 \
    libffi-dev \
    shared-mime-info \
    fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

EXPOSE 8000
# Shell form so $PORT (injected by Railway and other PaaS) is honored; falls back
# to 8000 for local `docker run` / docker-compose.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips=*"]
