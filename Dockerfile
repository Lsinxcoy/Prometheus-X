FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install -e ".[full]"
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "prometheus_x.services.http_server:app", "--host", "0.0.0.0", "--port", "8000"]
