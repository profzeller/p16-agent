FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY agent/ ./agent/

# Expose port
EXPOSE 9100

# Run the application
CMD ["uvicorn", "agent.main:app", "--host", "0.0.0.0", "--port", "9100"]
