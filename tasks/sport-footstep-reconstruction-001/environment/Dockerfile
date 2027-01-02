FROM python:3.12-slim-bookworm
RUN pip install --no-cache-dir numpy==2.2.6 scipy==1.15.3 pillow==11.3.0 opencv-python-headless==4.12.0.88

WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
