FROM python:3.11-slim

WORKDIR /app
RUN useradd -m -u 1000 appuser

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY mcp_server.py openai_mcp_bridge.py ./
USER appuser

EXPOSE 8000
CMD ["uvicorn", "openai_mcp_bridge:app", "--host", "0.0.0.0", "--port", "8000"]
