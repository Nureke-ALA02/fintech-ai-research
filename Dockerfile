
FROM python:3.11.18-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /workspace

RUN groupadd --system research \
    && useradd --system --gid research --create-home research \
    && mkdir -p /workspace \
    && chown -R research:research /workspace

COPY requirements.txt /tmp/requirements.txt

RUN python -m pip install --upgrade pip==24.3.1 \
    && python -m pip install -r /tmp/requirements.txt \
    && python -m pip check

EXPOSE 8888

USER research

CMD ["jupyter", "lab", \
     "--ip=0.0.0.0", \
     "--port=8888", \
     "--no-browser", \
     "--ServerApp.root_dir=/workspace", \
     "--ServerApp.open_browser=False"]
