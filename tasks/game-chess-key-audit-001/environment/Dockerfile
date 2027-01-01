FROM python:3.11-slim

RUN python3 -m pip install --no-cache-dir chess==1.11.2 pillow numpy scipy
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
