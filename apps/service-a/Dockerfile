FROM python:3.12-slim

WORKDIR /app
COPY apps/service-a/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY apps/service-a /app/service
COPY libs /app/libs
ENV PYTHONPATH=/app
EXPOSE 8001
CMD ["uvicorn", "service.main:app", "--host", "0.0.0.0", "--port", "8001"]
