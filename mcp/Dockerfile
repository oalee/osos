FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin osos
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt pyyaml
COPY server.py test_server.py ./
USER 10001
EXPOSE 8000
CMD ["python", "server.py"]
