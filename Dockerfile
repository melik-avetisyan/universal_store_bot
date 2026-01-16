FROM python:3.12-slim-bookworm

RUN pip install --no-cache-dir --upgrade pip

WORKDIR /app

COPY . /app

RUN pip install --no-cache-dir -r requirements.txt

ENTRYPOINT ["sh", "-c"]
CMD ["python3 -m migrations.schema && python3 main.py"]
