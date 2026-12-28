FROM python:3.11-slim
RUN python -m pip install --no-cache-dir numpy==1.26.4 scipy==1.13.1 Pillow==11.3.0 opencv-python-headless==4.11.0.86
WORKDIR /workspace
COPY assets/ /workspace/
RUN touch -t 200001010000.00 /workspace/*.png /workspace/rows.json
CMD ["sleep", "infinity"]
