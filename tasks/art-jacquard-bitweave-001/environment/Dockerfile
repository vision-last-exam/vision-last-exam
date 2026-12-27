FROM python:3.11-slim

RUN pip install --no-cache-dir \
    numpy \
    pillow

WORKDIR /workspace
COPY assets/ /workspace/

CMD ["sleep", "infinity"]