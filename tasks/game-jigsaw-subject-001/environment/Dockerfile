FROM python:3.12-slim
RUN pip install --no-cache-dir numpy pillow scipy
WORKDIR /workspace
COPY assets/A.png assets/B.png assets/C.png assets/D.png /workspace/
CMD ["sleep", "infinity"]
