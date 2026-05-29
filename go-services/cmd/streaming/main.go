// Команда streaming — HTTP-сервис защищённой раздачи HLS.
package main

import (
	"log"
	"net/http"

	"videoplatform/internal/config"
	"videoplatform/internal/hls"
	"videoplatform/internal/metrics"
)

func main() {
	cfg := config.Load()

	mux := http.NewServeMux()
	mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(http.StatusOK)
		_, _ = w.Write([]byte("ok"))
	})
	mux.HandleFunc("GET /metrics", metrics.Handler)
	mux.HandleFunc("GET /hls/{lesson}/{file...}", hls.Handler(cfg.HLSDir, cfg.SigningKey))

	addr := ":" + cfg.StreamPort
	log.Printf("streaming: слушаю %s, HLS из %s", addr, cfg.HLSDir)
	if err := http.ListenAndServe(addr, logging(mux)); err != nil {
		log.Fatalf("streaming: %v", err)
	}
}

// logging — простое логирование запросов.
func logging(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		log.Printf("%s %s", r.Method, r.URL.Path)
		next.ServeHTTP(w, r)
	})
}
