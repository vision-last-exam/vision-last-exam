FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
RUN python -m pip install --no-cache-dir numpy==2.2.6 scipy==1.15.3 opencv-python-headless==4.11.0.86 pillow==11.2.1
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
