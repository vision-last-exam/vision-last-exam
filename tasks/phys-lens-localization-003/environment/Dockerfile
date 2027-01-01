FROM python:3.13-slim
RUN python -m pip install --no-cache-dir numpy==2.4.4 scipy==1.16.3 Pillow==12.2.0
WORKDIR /workspace
ENV OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 OMP_NUM_THREADS=2 NUMEXPR_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY assets/ /workspace/assets/
CMD ["sleep","infinity"]
