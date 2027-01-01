FROM python:3.11-slim

RUN pip install --no-cache-dir numpy pillow scipy opencv-python-headless

WORKDIR /workspace
COPY assets/ropes/ /workspace/ropes/
RUN for i in 1 2 3 4 5 6 7 8; do test -s "/workspace/ropes/rope_${i}.png" || exit 1; done

CMD ["sleep", "infinity"]
