FROM python:3.12-slim
WORKDIR /eco
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
RUN mkdir /data && chown 1000:1000 /data
USER 1000:1000
ENV DATABASE_URL=sqlite:////data/eco-radiology.db PYTHONDONTWRITEBYTECODE=1
# NumPy cukup satu utas, dan memori bekas citra dipakai ulang alih-alih menumpuk di tiap utas.
ENV OPENBLAS_NUM_THREADS=1 MALLOC_ARENA_MAX=2
EXPOSE 8000
HEALTHCHECK --interval=5s CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/health')"]
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--no-server-header"]
