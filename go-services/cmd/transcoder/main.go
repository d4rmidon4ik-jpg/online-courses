// Команда transcoder — HTTP-сервис транскодинга видео в адаптивный HLS.
//
// Обработка асинхронная: POST /transcode сразу отвечает 202 и запускает
// ffmpeg в фоне, а по завершении дёргает callback_url на стороне Django,
// чтобы тот обновил статус урока. Так воркеры Django не блокируются.
package main

import (
	"bytes"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"log"
	"net/http"
	"strconv"
	"time"

	"videoplatform/internal/config"
	"videoplatform/internal/metrics"
	"videoplatform/internal/transcode"
)

type transcodeRequest struct {
	LessonID    int    `json:"lesson_id"`
	SourcePath  string `json:"source_path"`
	CallbackURL string `json:"callback_url"`
}

type callbackPayload struct {
	LessonID        int    `json:"lesson_id"`
	Status          string `json:"status"` // ready | failed
	DurationSeconds int    `json:"duration_seconds"`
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

		// Принимаем задачу и сразу отвечаем — обработка в фоне.
		go process(cfg, req)
		w.WriteHeader(http.StatusAccepted)
		_, _ = w.Write([]byte(`{"status":"processing"}`))
	})

	addr := ":" + cfg.TransPort
	log.Printf("transcoder: слушаю %s, вывод HLS в %s", addr, cfg.HLSDir)
	if err := http.ListenAndServe(addr, mux); err != nil {
		log.Fatalf("transcoder: %v", err)
	}
}

// process выполняет транскодинг и сообщает результат через callback.
func process(cfg config.Config, req transcodeRequest) {
	log.Printf("transcode: урок %d, источник %s", req.LessonID, req.SourcePath)
	res, err := transcode.Transcode(cfg.HLSDir, req.LessonID, req.SourcePath)
	payload := callbackPayload{LessonID: req.LessonID}
	if err != nil {
		metrics.IncTranscodeFail()
		log.Printf("transcode: ошибка урок %d: %v", req.LessonID, err)
		payload.Status = "failed"
	} else {
		metrics.IncTranscodeOK()
		payload.Status = "ready"
		payload.DurationSeconds = res.DurationSeconds
		log.Printf("transcode: урок %d готов (%d c)", req.LessonID, res.DurationSeconds)
	}
	if req.CallbackURL != "" {
		sendCallback(req.CallbackURL, cfg.SigningKey, payload)
	}
}

// signCallback подписывает тело с временной меткой: HMAC-SHA256(key, ts+"."+body).
// Подпись привязана к телу и к моменту времени — защита от подмены и replay.
func signCallback(secret, timestamp string, body []byte) string {
	mac := hmac.New(sha256.New, []byte(secret))
	mac.Write([]byte(timestamp))
	mac.Write([]byte("."))
	mac.Write(body)
	return hex.EncodeToString(mac.Sum(nil))
}

// sendCallback уведомляет Django о результате. Аутентификация — подпись тела.
func sendCallback(url, secret string, payload callbackPayload) {
	body, _ := json.Marshal(payload)
	httpReq, err := http.NewRequest(http.MethodPost, url, bytes.NewReader(body))
	if err != nil {
		log.Printf("transcode: не удалось собрать callback: %v", err)
		return
	}
	timestamp := strconv.FormatInt(time.Now().Unix(), 10)
	httpReq.Header.Set("Content-Type", "application/json")
	httpReq.Header.Set("X-Callback-Timestamp", timestamp)
	httpReq.Header.Set("X-Callback-Signature", signCallback(secret, timestamp, body))

	client := &http.Client{Timeout: 15 * time.Second}
	resp, err := client.Do(httpReq)
	if err != nil {
		log.Printf("transcode: callback не доставлен (урок %d): %v", payload.LessonID, err)
		return
	}
	defer resp.Body.Close()
	if resp.StatusCode >= 300 {
		log.Printf("transcode: callback вернул %d (урок %d)", resp.StatusCode, payload.LessonID)
	}
}
