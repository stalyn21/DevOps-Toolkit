FROM alpine:3.24
WORKDIR /app
COPY download.sh .
ARG TOKEN
ENV TOKEN=$TOKEN
RUN ./download.sh "$TOKEN" > data
CMD ["cat", "data"]
