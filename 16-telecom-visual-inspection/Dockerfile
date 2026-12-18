FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt ./requirements.txt
COPY 16-telecom-visual-inspection/requirements-vision.txt ./requirements-vision.txt
RUN pip install --no-cache-dir -r requirements.txt -r requirements-vision.txt
COPY 16-telecom-visual-inspection/src ./src
COPY 16-telecom-visual-inspection/app ./app
COPY 16-telecom-visual-inspection/scripts ./scripts
RUN python scripts/train.py --epochs 1 --samples 90
EXPOSE 8000
CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000"]
