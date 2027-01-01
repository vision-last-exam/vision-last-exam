FROM python:3.11-slim
RUN pip install --no-cache-dir numpy==2.3.5 scipy==1.16.3 opencv-python-headless==4.13.0.92 pillow==11.3.0
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
