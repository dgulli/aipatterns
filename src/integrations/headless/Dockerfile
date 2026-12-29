FROM python:3.12-slim

WORKDIR /app

# Install uv for fast dependency resolution.
RUN pip install --no-cache-dir uv

# Copy dependency manifest first for layer caching.
COPY pyproject.toml ./
RUN uv pip install --system --no-cache .

# Copy application source.
COPY . .

EXPOSE 8080

CMD ["uvicorn", "handler:app", "--host", "0.0.0.0", "--port", "8080"]
