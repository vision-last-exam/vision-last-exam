FROM python:3.12-slim
RUN python -m pip install --no-cache-dir numpy scipy Pillow
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /workspace
COPY assets/ /workspace/assets/
CMD ["sleep", "infinity"]
