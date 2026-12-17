FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt pytest
COPY src/ src/
COPY web/ web/
COPY data/ data/
COPY tests/ tests/
COPY run_demo.py .
CMD ["python", "run_demo.py"]
