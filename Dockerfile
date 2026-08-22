# Production image for Google Cloud Run
FROM python:3.11-slim

WORKDIR /app

# System deps kept minimal — scikit-learn/pandas wheels are precompiled
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Train the model at image build time so the container starts ready to serve
# predictions immediately (no first-request delay, no missing-model errors).
RUN python train_model.py

ENV PORT=8080
EXPOSE 8080

# gunicorn: production WSGI server, 2 workers is plenty for a capstone-scale app
CMD exec gunicorn --bind 0.0.0.0:${PORT} --workers 2 --threads 4 --timeout 60 app:app
