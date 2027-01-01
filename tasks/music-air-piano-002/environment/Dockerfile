FROM python:3.11-slim AS runtime
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy pillow scipy opencv-python-headless

FROM runtime AS prepare
WORKDIR /source
ADD --checksum=sha256:4071e8257759a7f95602762159d151a4e8514f09747af8d34573ab583bed7473 https://raw.githubusercontent.com/YoujunZhao/vision-last-exam/14c0d708b113900c17cadd8465e6bcc2d816dcc5/tasks/music-air-piano-001/environment/assets/A.mp4 A.mp4
ADD --checksum=sha256:80cd95bba4f9dd7ec1ab64beb9b26c7290734c6feb17f02cf9ddb0e310cec2bc https://raw.githubusercontent.com/YoujunZhao/vision-last-exam/14c0d708b113900c17cadd8465e6bcc2d816dcc5/tasks/music-air-piano-001/environment/assets/B.mp4 B.mp4
RUN set -eu; mkdir /clips; for v in A B; do \
    ffmpeg -nostdin -loglevel error -i "$v.mp4" -map 0:v:0 -an -map_metadata -1 \
      -frames:v 300 -c:v libx264 -qp 0 -preset fast -threads 4 -pix_fmt yuv420p "/clips/$v.mp4"; \
    ffmpeg -nostdin -loglevel error -i "/clips/$v.mp4" -f rawvideo -pix_fmt yuv420p - | sha256sum > "$v.sha"; \
    done; \
    grep -q '^780122ee6129cf360afd16e511feec1a94ec02ca0ec6b2a3cfbab0006335e8ea ' A.sha; \
    grep -q '^71d730cd71001afb2100f6efaf32e15bf0262749b2b47ac1f9f279d8009a4377 ' B.sha

FROM runtime
WORKDIR /workspace
COPY --from=prepare /clips/ /workspace/
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
