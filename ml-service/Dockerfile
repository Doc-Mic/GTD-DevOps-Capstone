FROM python:3.12-slim

ENV FLASK_HOST=0.0.0.0 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY app.py dataset.py forest.py ./

EXPOSE 5000
CMD ["python", "app.py"]
