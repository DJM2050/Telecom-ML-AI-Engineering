FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /workspace
COPY 13-telecom-platform/requirements.txt ./requirements.txt
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY 11-integrated-network-assurance ./11-integrated-network-assurance
COPY 12-telecom-data-integration ./12-telecom-data-integration
COPY 13-telecom-platform ./13-telecom-platform
COPY 14-telecom-inventory-analytics ./14-telecom-inventory-analytics
COPY 15-ai-ran-kpi-forecasting-rapp ./15-ai-ran-kpi-forecasting-rapp
COPY 17-tower-antenna-inspection/src/tower_inspection ./17-tower-antenna-inspection/src/tower_inspection
COPY 17-tower-antenna-inspection/sample_data/site_inspection_reports.json ./17-tower-antenna-inspection/sample_data/site_inspection_reports.json
RUN useradd --create-home --uid 10001 appuser && chown -R appuser:appuser /workspace
USER appuser
WORKDIR /workspace/13-telecom-platform
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
