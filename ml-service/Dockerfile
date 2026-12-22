FROM python:3.12-slim AS runtime

ENV FLASK_HOST=0.0.0.0 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY app.py dataset.py forest.py ./

EXPOSE 5000
CMD ["python", "app.py"]

FROM runtime AS public_wsgi
RUN python -m pip install --no-cache-dir gunicorn==27.0.1
USER 65534:65534
CMD ["gunicorn", "--no-control-socket", "--bind=0.0.0.0:5000", "--workers=1", "--threads=2", "--timeout=600", "--access-logfile=-", "app:create_app()"]

FROM runtime AS local
