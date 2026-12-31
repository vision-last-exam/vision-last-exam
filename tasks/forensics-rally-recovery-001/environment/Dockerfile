FROM python:3.11-slim
RUN --mount=type=cache,id=vle-gear-py311,target=/wheels,sharing=locked \
    set -e; \
    set -- numpy==2.2.6 scipy==1.15.3 pillow==11.3.0 av==14.2.0 opencv-python-headless==5.1.0.95; \
    if ! pip install --dry-run --no-index --find-links=/wheels "$@" >/dev/null 2>&1; then \
        pip download --disable-pip-version-check --only-binary=:all: -d /wheels "$@"; \
    fi; \
    pip install --root-user-action=ignore --no-index --find-links=/wheels "$@"
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
