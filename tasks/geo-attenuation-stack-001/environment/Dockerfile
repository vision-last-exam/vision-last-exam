FROM python:3.12-slim
RUN pip install --no-cache-dir --disable-pip-version-check numpy==2.2.6 Pillow==12.0.0 scipy==1.15.3 opencv-python-headless==4.12.0.88
WORKDIR /workspace
COPY assets/ /workspace/assets/
CMD ["sleep", "infinity"]
