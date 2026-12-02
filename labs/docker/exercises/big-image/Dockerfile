FROM alpine:3.24
RUN apk add --no-cache build-base
COPY hello.c .
RUN gcc -O2 -o /usr/local/bin/hello hello.c
CMD ["hello"]
