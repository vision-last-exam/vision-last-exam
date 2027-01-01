FROM python:3.11-slim
RUN --mount=type=secret,id=proxy_ca if [ -f /run/secrets/proxy_ca ]; then export PIP_CERT=/run/secrets/proxy_ca; fi; python -m pip install --no-cache-dir numpy==2.2.6 scipy==1.15.3 opencv-python-headless==4.12.0.88 pillow==11.3.0
WORKDIR /workspace
COPY assets/ /workspace/
# Asset timestamps and access modes must not encode the generation order.
RUN chmod 0644 /workspace/* && touch -d @946684800 /workspace/*
CMD ["sleep", "infinity"]
