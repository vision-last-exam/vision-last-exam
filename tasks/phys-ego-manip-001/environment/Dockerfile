FROM python:3.11-slim

RUN pip install --no-cache-dir \
    numpy \
    scipy \
    opencv-python-headless \
    pillow

WORKDIR /workspace
COPY assets/ /workspace/

CMD ["sleep", "infinity"]
