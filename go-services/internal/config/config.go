// Package config читает настройки сервисов из переменных окружения.
package config

import (
	"os"
	"strconv"
)

// Config — общие настройки для streaming и transcoder.
type Config struct {
	SigningKey string // общий HMAC-секрет (совпадает с Django)
	MediaRoot  string // корень общего тома
	HLSDir     string // каталог с готовыми HLS
	StreamPort string
	TransPort  string
}

// Load собирает конфигурацию из окружения с разумными значениями по умолчанию.
func Load() Config {
	mediaRoot := getenv("MEDIA_ROOT", "/media")
	return Config{
		SigningKey: getenv("STREAM_SIGNING_KEY", "dev-shared-secret"),
		MediaRoot:  mediaRoot,
		HLSDir:     getenv("HLS_DIR", mediaRoot+"/hls"),
		StreamPort: getenv("STREAM_PORT", "8081"),
		TransPort:  getenv("TRANSCODER_PORT", "8082"),
	}
}

func getenv(key, fallback string) string {
	if v, ok := os.LookupEnv(key); ok && v != "" {
		return v
	}
	return fallback
}

// AtoiDefault — безопасный парсинг int с запасным значением.
func AtoiDefault(s string, fallback int) int {
	if n, err := strconv.Atoi(s); err == nil {
		return n
	}
	return fallback
}
