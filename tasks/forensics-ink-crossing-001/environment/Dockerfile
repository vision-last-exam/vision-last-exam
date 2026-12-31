FROM python:3.11-slim
RUN pip install --no-cache-dir numpy pillow scipy opencv-python-headless
WORKDIR /workspace
COPY assets/ /workspace/assets/
CMD ["sleep", "infinity"]
