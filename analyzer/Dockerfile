FROM python:3.11-slim
WORKDIR /app
COPY analyzer/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY backend/scoring.py /app/scoring.py
COPY analyzer/main.py /app/main.py
ENV PYTHONPATH=/app
CMD ["python", "main.py"]
