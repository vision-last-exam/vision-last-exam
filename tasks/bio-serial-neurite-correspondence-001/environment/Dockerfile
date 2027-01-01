FROM python:3.11-slim
RUN pip install --no-cache-dir numpy==2.2.6 scipy==1.15.3 pillow==11.3.0 opencv-python-headless==5.1.0.95
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep","infinity"]
