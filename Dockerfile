FROM ghcr.io/astral-sh/uv:python3.14-alpine

WORKDIR /app

# Install dependencies.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

# Add actual source code.
COPY blockchain.py ./

EXPOSE 5000

CMD ["uv", "run", "--no-sync", "blockchain.py", "--port", "5000"]
