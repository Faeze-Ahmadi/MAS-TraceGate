FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV HOME=/tmp
ENV YOLO_CONFIG_DIR=/tmp/ultralytics
ENV OMP_NUM_THREADS=2
ENV MKL_NUM_THREADS=2

RUN pip install --no-cache-dir --retries 10 --timeout 120 \
    torch==2.5.1 torchvision==0.20.1 \
    --index-url https://download.pytorch.org/whl/cpu

RUN pip install --no-cache-dir --retries 10 --timeout 120 \
    ultralytics==8.3.40 numpy==1.26.4 \
    opencv-python==4.10.0.84

RUN pip uninstall -y opencv-python && \
    pip install --no-cache-dir --retries 10 --timeout 120 \
    opencv-python-headless==4.10.0.84

WORKDIR /opt/models

RUN python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"

WORKDIR /workspace