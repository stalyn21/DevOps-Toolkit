FROM python:3.13-slim
RUN pip install --no-cache-dir prometheus-client==0.26.0 \
  && useradd --create-home --uid 1000 dev
COPY shop.py /app/shop.py
USER 1000
EXPOSE 8080
CMD ["python", "-u", "/app/shop.py"]
