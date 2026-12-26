FROM python:3.11-slim-bookworm

RUN pip install --no-cache-dir numpy scipy pillow opencv-python-headless

WORKDIR /workspace
COPY assets/ /workspace/

CMD ["sleep", "infinity"]
