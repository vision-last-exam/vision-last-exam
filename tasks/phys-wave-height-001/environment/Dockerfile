FROM python:3.11-slim
RUN python -m pip install --no-cache-dir numpy==1.26.4 scipy==1.13.1 Pillow==11.3.0
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
