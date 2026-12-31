# VLE solver environment. solution/ and tests/ are never part of this build context.
FROM python:3.11-slim


RUN pip install --no-cache-dir \
    numpy \
    pillow \
    av imageio-ffmpeg opencv-python-headless \
    scipy

WORKDIR /workspace
COPY assets/ /workspace/

CMD ["sleep", "infinity"]
