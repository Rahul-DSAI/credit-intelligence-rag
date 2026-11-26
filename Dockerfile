FROM python:3.9
WORKDIR /app
COPY requirements.txt .
RUN apt-get update && apt-get install -y sqlite3
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE $APP_PORT
CMD ["python3", "app/main.py"]
