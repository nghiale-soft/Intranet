FROM python:3.13-slim-bookworm

RUN apt-get update \
  && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-vie \
  && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir flask pypdfium2 pytesseract pillow

WORKDIR /app
COPY app.py ./
EXPOSE 8000
CMD ["python", "app.py"]
