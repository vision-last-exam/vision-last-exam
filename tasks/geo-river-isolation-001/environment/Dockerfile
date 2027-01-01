FROM python:3.11-slim

ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
RUN python -m pip install --no-cache-dir numpy pillow

WORKDIR /workspace
COPY assets/ /workspace/

CMD ["sleep", "infinity"]
