FROM python:3.11-slim
RUN python -m pip install --no-cache-dir numpy==1.26.4 scipy==1.13.1 Pillow==11.3.0 opencv-python-headless==4.11.0.86 pycolmap==4.2.1
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
