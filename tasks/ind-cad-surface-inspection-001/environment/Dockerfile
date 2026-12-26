FROM python:3.11-slim
RUN pip install --no-cache-dir 'numpy==2.3.5' 'scipy==1.17.0' 'Pillow==13.0.0' opencv-python-headless
WORKDIR /workspace
COPY assets/ /workspace/assets/
CMD ["sleep", "infinity"]
