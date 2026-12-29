FROM python:3.12-slim

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

# Copy project files
COPY pyproject.toml .
COPY server.py .

# Install dependencies
RUN uv pip install --system --no-cache -r <(uv export --format requirements-txt --no-hashes)

ENV PORT=8080

CMD ["python", "server.py"]
