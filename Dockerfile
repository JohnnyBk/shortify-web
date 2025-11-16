FROM python:3.11-slim
RUN apt-get update && apt-get install -y ffmpeg git build-essential libgl1-all-dev
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . /app
ENTRYPOINT ["python", "main.py"]
