FROM python:3.11-slim-bookworm

RUN pip install --no-cache-dir --timeout 150 numpy scipy pillow opencv-python-headless networkx

WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
