FROM python:3.12-slim
RUN pip install --no-cache-dir numpy==2.6.0 pillow==13.0.0 opencv-python-headless==5.1.0.95 scipy==1.18.1
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
