// Команда transcoder — HTTP-сервис транскодинга видео в адаптивный HLS.
package main

import (
	"encoding/json"
	"log"
	"net/http"

	"videoplatform/internal/config"
	"videoplatform/internal/metrics"
	"videoplatform/internal/transcode"
)

type transcodeRequest struct {
	LessonID   int    `json:"lesson_id"`
	SourcePath string `json:"source_path"`
}

func main() {
	cfg := config.Load()

	mux := http.NewServeMux()
	mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(http.StatusOK)
		_, _ = w.Write([]byte("ok"))
	})
	mux.HandleFunc("GET /metrics", metrics.Handler)
	mux.HandleFunc("POST /transcode", func(w http.ResponseWriter, r *http.Request) {
		var req transcodeRequest
		if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
			http.Error(w, "bad json", http.StatusBadRequest)
			return
		}
		if req.LessonID == 0 || req.SourcePath == "" {
			http.Error(w, "lesson_id и source_path обязательны", http.StatusBadRequest)
			return
		}

		log.Printf("transcode: урок %d, источник %s", req.LessonID, req.SourcePath)
		res, err := transcode.Transcode(cfg.HLSDir, req.LessonID, req.SourcePath)
		if err != nil {
			metrics.IncTranscodeFail()
			log.Printf("transcode: ошибка: %v", err)
			http.Error(w, err.Error(), http.StatusInternalServerError)
			return
		}
		metrics.IncTranscodeOK()
		w.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(w).Encode(res)
	})

	addr := ":" + cfg.TransPort
	log.Printf("transcoder: слушаю %s, вывод HLS в %s", addr, cfg.HLSDir)
	if err := http.ListenAndServe(addr, mux); err != nil {
		log.Fatalf("transcoder: %v", err)
	}
}
