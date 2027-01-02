FROM python:3.11-slim
RUN python -m pip install --no-cache-dir numpy==2.2.6 scipy==1.15.3 pillow==11.3.0 opencv-python-headless==4.12.0.88
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENCV_FOR_THREADS_NUM=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /workspace
COPY assets/ /workspace/assets/
CMD ["sleep", "infinity"]
