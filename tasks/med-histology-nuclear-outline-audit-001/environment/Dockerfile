FROM python:3.12-slim
RUN pip install --no-cache-dir numpy==2.2.6 scipy==1.15.3 opencv-python-headless==5.1.0.95 pillow==11.3.0
WORKDIR /workspace
COPY assets/ /workspace/assets/
CMD ["sleep", "infinity"]
