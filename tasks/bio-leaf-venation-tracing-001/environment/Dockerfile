FROM python:3.11-slim
RUN pip install --no-cache-dir numpy==2.2.6 scipy==1.15.3 pillow==11.3.0 scikit-image==0.25.2 opencv-python-headless==4.12.0.88
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
