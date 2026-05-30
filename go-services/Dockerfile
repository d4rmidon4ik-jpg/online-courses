# Сборка обоих сервисов из одного модуля: образ выбирается аргументом SERVICE
# (streaming или transcoder).
FROM golang:1.26-alpine AS build
WORKDIR /src
COPY go.mod ./
RUN go mod download
COPY . .
ARG SERVICE
RUN CGO_ENABLED=0 go build -trimpath -o /out/app ./cmd/${SERVICE}

FROM alpine:3.20
# ffmpeg нужен транскодеру; для streaming он безвреден (общий образ).
RUN apk add --no-cache ffmpeg ca-certificates
COPY --from=build /out/app /usr/local/bin/app
EXPOSE 8081 8082
ENTRYPOINT ["/usr/local/bin/app"]
