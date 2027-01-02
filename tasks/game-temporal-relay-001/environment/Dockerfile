FROM python:3.11-slim
RUN pip install --no-cache-dir numpy==2.2.6 scipy==1.15.3 opencv-python-headless==4.13.0.92
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
