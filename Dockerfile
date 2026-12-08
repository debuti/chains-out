# chainsout en contenedor: daemon que ejecuta `run` cada hora y marca los 👍/👎.
# La configuración (.env, profile/searches/companies.yaml) y la base de datos se montan en /data.
FROM node:22-bookworm-slim
RUN npm install -g --silent @anthropic-ai/claude-code@2.1.321 && npm cache clean --force
COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv UV_LINK_MODE=copy UV_PYTHON_INSTALL_DIR=/opt/python \
    PATH=/opt/venv/bin:$PATH PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project -q
COPY chainsout ./chainsout
RUN uv sync --frozen --no-dev -q
USER node
ENV HOME=/home/node CHAINSOUT_HOME=/data CLAUDE_BIN=/usr/local/bin/claude
CMD ["chainsout", "daemon", "--every", "1", "--start", "7", "--end", "23", "--buttons", "5"]
