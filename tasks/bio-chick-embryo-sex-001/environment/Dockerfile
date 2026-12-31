# VLE solver environment. Build context contains only environment/.
FROM python:3.11-slim

RUN pip install --no-cache-dir numpy pillow scipy && \
    pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu

WORKDIR /workspace
COPY assets/ /workspace/

CMD ["sleep", "infinity"]
