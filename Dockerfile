FROM python:3.12-slim

# Tesseract is only used to double-check quotes on scanned pages (injection guard)
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-ind libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 user
WORKDIR /home/user/app
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=user . .
USER user

# PORT is set by the host (Render: 10000); 7860 is the local and Hugging Face default
EXPOSE 7860
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
