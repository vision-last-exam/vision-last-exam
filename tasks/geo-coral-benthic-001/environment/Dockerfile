FROM python:3.12-slim

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /workspace

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    numpy==2.2.4 \
    pillow==11.1.0 \
    scipy==1.15.2 \
    scikit-image==0.25.2 \
    scikit-learn==1.6.1 \
    opencv-python-headless==4.11.0.86

COPY assets /workspace/assets
RUN chmod -R a+rX /workspace/assets

CMD ["sleep", "infinity"]
