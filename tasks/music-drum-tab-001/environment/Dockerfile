FROM python:3.12.16-bookworm@sha256:bbd44eaa651f18cc0807e7bc5f758bbfc87470bf3e27dd6e471022a9b325dd9d
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg git \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m pip install --no-cache-dir numpy==2.2.6 scipy==1.15.3 opencv-python-headless==4.12.0.88 pillow==11.2.1
RUN useradd --create-home --shell /bin/bash developer
WORKDIR /workspace
COPY assets/ /workspace/
RUN mkdir -p /workspace/project && chown -R developer:developer /workspace
USER developer
RUN set -eu; \
    command -v bash; git --version; python3 -V; \
    [ -z "$(find /workspace -name .git -print -quit)" ]; \
    cd /workspace/project; \
    git init -q --initial-branch=main; \
    git config user.name Anonymous; \
    git config user.email anonymous@example.invalid; \
    git config core.logAllRefUpdates false; \
    git add -A; \
    GIT_AUTHOR_DATE='2000-01-01T00:00:00Z' GIT_COMMITTER_DATE='2000-01-01T00:00:00Z' \
      git -c commit.gpgsign=false commit -q --allow-empty -m 'Initial commit'; \
    [ -z "$(git remote)" ]; \
    [ -z "$(git status --porcelain)" ]; \
    [ "$(git rev-list --count --all)" = 1 ]; \
    [ "$(git for-each-ref --format='%(refname)')" = refs/heads/main ]
CMD ["sleep", "infinity"]
