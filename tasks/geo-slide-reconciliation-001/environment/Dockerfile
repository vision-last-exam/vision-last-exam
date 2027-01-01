FROM python:3.11-slim
RUN pip install --no-cache-dir --only-binary=:all: numpy==2.2.6 scipy==1.15.3 Pillow==11.3.0
RUN pip install --no-cache-dir --only-binary=:all: --timeout=25 --retries=2 opencv-python-headless==4.12.0.88
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep","infinity"]
