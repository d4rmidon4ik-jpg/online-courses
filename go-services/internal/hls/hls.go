// Package hls раздаёт защищённые токеном файлы HLS (плейлисты и сегменты).
package hls

import (
	"net/http"
	"path/filepath"
	"strconv"
	"strings"

	"videoplatform/internal/auth"
	"videoplatform/internal/metrics"
)

// Handler возвращает обработчик защищённой раздачи HLS.
//
// Ожидается маршрут вида "GET /hls/{lesson}/{file...}". Токен берётся из
// заголовка Authorization: Bearer <token> или из query-параметра ?token=.
func Handler(hlsDir, signingKey string) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		lessonStr := r.PathValue("lesson")
		file := r.PathValue("file")

		token := extractToken(r)
		if token == "" {
			deny(w, "missing token")
			return
		}
		claims, err := auth.Verify(token, signingKey)
		if err != nil {
			deny(w, err.Error())
			return
		}
		lessonID, err := strconv.Atoi(lessonStr)
		if err != nil || claims.LessonID != lessonID {
			deny(w, "token not valid for this lesson")
			return
		}

		// Защита от выхода за пределы каталога урока.
		base := filepath.Join(hlsDir, lessonStr)
		target := filepath.Join(base, filepath.Clean("/"+file))
		if !strings.HasPrefix(target, base) {
			http.Error(w, "forbidden", http.StatusForbidden)
			return
		}

		setContentType(w, target)
		if strings.HasSuffix(target, ".m3u8") {
			metrics.IncPlaylist()
		} else if strings.HasSuffix(target, ".ts") {
			metrics.IncSegment()
		}
		http.ServeFile(w, r, target)
	}
}

func extractToken(r *http.Request) string {
	if h := r.Header.Get("Authorization"); strings.HasPrefix(h, "Bearer ") {
		return strings.TrimPrefix(h, "Bearer ")
	}
	return r.URL.Query().Get("token")
}

func setContentType(w http.ResponseWriter, path string) {
	switch {
	case strings.HasSuffix(path, ".m3u8"):
		w.Header().Set("Content-Type", "application/vnd.apple.mpegurl")
	case strings.HasSuffix(path, ".ts"):
		w.Header().Set("Content-Type", "video/mp2t")
	}
}

func deny(w http.ResponseWriter, msg string) {
	metrics.IncDenied()
	http.Error(w, "access denied: "+msg, http.StatusForbidden)
}
