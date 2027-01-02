FROM python:3.11-slim

RUN pip install --no-cache-dir numpy pillow opencv-python-headless scipy

WORKDIR /workspace
COPY assets/bands/ /workspace/bands/

CMD ["sleep", "infinity"]
