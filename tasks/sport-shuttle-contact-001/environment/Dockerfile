FROM python:3.11-slim

RUN pip install --no-cache-dir numpy==2.2.6 opencv-python-headless==4.12.0.88 pillow scipy
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
