
FROM python:3.11-slim

WORKDIR /app

# Copy all modular requirements
COPY requirements/ ./requirements/

# Install all dependency groups
RUN pip install --no-cache-dir -r requirements/base.txt \
    && pip install --no-cache-dir -r requirements/dev.txt \
    && pip install --no-cache-dir -r requirements/gpu.txt \
    && pip install --no-cache-dir -r requirements/inference.txt \
    && pip install --no-cache-dir -r requirements/requirements.txt

# Copy application
COPY . .

EXPOSE 7860

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]
