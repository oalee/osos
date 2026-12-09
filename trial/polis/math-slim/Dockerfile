# OSOS trial: slim image for the Polis math poller only (no torch / UMAP / LLM stack).
# The official delphi image pulled in torch and CUDA libs (>10 GB of build cache), too big for this trial host.
FROM python:3.12-slim-bookworm
WORKDIR /app
RUN pip install --no-cache-dir "numpy<2" "pandas>=2.1.4" "sqlalchemy==2.0.44" "psycopg2-binary==2.9.10" \
    "scikit-learn>=1.4.2" "scipy>=1.12.0" "tqdm" "boto3==1.34.70" "pydantic>=2.11.9" "colorlog" \
    "python-dotenv" "requests" "natsort" "typing_extensions" "certifi" pyyaml click threadpoolctl
COPY polismath/ ./polismath/
COPY scripts/ ./scripts/
COPY *.py ./
ENV PYTHONPATH=/app PYTHONUNBUFFERED=1
