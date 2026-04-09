FROM python:3.11-slim

WORKDIR /app

# Install dependencies first (layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose the default server port
EXPOSE 8080

# Run the MCP server
CMD ["python", "main.py", "--host", "0.0.0.0", "--port", "8080"]
