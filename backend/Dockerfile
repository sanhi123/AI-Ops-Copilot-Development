FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN python -m pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu \
    --default-timeout=120 \
    --retries=10 \
    --use-deprecated=legacy-resolver \
    -r requirements.txt

# sentence-transformers 3.x requires the pre-1.0 Hugging Face client API.
# Pin after the legacy resolver so transitive packages cannot select 2.x.
RUN python -m pip install --no-cache-dir "huggingface-hub==0.36.0"

# Install OS dependencies for Playwright Chromium and install browsers
RUN apt-get update && apt-get install -y \
    wget \
    ca-certificates \
    fonts-liberation \
    libglib2.0-0 \
    libnss3 \
    libgdk-pixbuf-2.0-0 \
    libatk-bridge2.0-0 \
    libx11-6 \
    libxcomposite1 \
    libxcursor1 \
    libxdamage1 \
    libxrandr2 \
    libasound2 \
    libgbm1 \
    libdrm2 \
    libxshmfence1 \
    libpangocairo-1.0-0 \
    libpango-1.0-0 \
    libgtk-3-0 \
    && rm -rf /var/lib/apt/lists/* \
    && python -m playwright install chromium

COPY . .

EXPOSE 8000

CMD ["sh", "-c", "alembic -c alembic.ini upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
