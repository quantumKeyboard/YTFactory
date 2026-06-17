FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    ffmpeg \
    imagemagick \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Create necessary directories
RUN mkdir -p config src assets/music assets/fonts assets/overlays \
    output/videos output/thumbnails output/audio output/subtitles output/scripts logs tests

COPY src/ ./src/
COPY main.py .

CMD ["python", "main.py"]
