FROM python:3.11-slim

RUN pip install --no-cache-dir numpy pillow opencv-python-headless scipy

WORKDIR /workspace
COPY assets/images/ /workspace/images/

CMD ["sleep", "infinity"]
