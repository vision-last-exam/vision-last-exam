FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    numpy \
    pillow \
    opencv-python-headless \
    scipy

WORKDIR /workspace
# The archive JPEG never enters a runtime layer. Exclude the clock from B.
COPY assets/A.png /workspace/A.png
RUN --mount=type=bind,source=assets,target=/capture \
    ffmpeg -nostdin -loglevel error -i /capture/B.jpg -map_metadata -1 \
      -filter_complex '[0:v]crop=2816:1584:1920:2150:exact=1,format=rgb24,format=gbrp,split=3[x][y][mask];[y]gblur=sigma=6[blur];[mask]lutrgb=r=0:g=0:b=0,drawbox=932:1065:22:25:white:fill[m];[x][blur][m]maskedmerge,format=rgb24' \
      -frames:v 1 -c:v png -pix_fmt rgb24 -fflags +bitexact -flags:v +bitexact /workspace/B.png

CMD ["sleep", "infinity"]
