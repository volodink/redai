FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml uv.lock .
COPY src ./src
RUN pip install --no-cache-dir uv==0.13.14 && uv sync --locked --no-dev --no-editable && useradd --create-home --uid 10001 redai
ENV PATH="/app/.venv/bin:$PATH"
USER redai
EXPOSE 8000
CMD ["uvicorn", "redai.main:app", "--host", "0.0.0.0", "--port", "8000"]
