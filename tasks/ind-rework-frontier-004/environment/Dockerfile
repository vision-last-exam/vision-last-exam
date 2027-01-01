FROM python:3.11-slim
RUN pip install --no-cache-dir --only-binary=:all: numpy==2.2.6 Pillow==11.3.0 imageio-ffmpeg==0.6.0
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep","infinity"]
