package hls

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"testing"
	"time"

	"videoplatform/internal/auth"
)

const key = "test-key"

func makeToken(lesson, uid int, ttl time.Duration, signingKey string) string {
	c := auth.Claims{LessonID: lesson, UserID: uid, Exp: time.Now().Add(ttl).Unix()}
	payload, _ := json.Marshal(c)
	b := base64.RawURLEncoding.EncodeToString(payload)
	mac := hmac.New(sha256.New, []byte(signingKey))
	mac.Write([]byte(b))
	return b + "." + base64.RawURLEncoding.EncodeToString(mac.Sum(nil))
}

func setup(t *testing.T) string {
	t.Helper()
	dir := t.TempDir()
	lessonDir := filepath.Join(dir, "1")
	if err := os.MkdirAll(lessonDir, 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(lessonDir, "master.m3u8"),
		[]byte("#EXTM3U\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	return dir
}

func doRequest(dir, lesson, file, token string) *httptest.ResponseRecorder {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /hls/{lesson}/{file...}", Handler(dir, key))
	req := httptest.NewRequest("GET", "/hls/"+lesson+"/"+file, nil)
	if token != "" {
		req.Header.Set("Authorization", "Bearer "+token)
	}
	rec := httptest.NewRecorder()
	mux.ServeHTTP(rec, req)
	return rec
}

func TestServesWithValidToken(t *testing.T) {
	dir := setup(t)
	rec := doRequest(dir, "1", "master.m3u8", makeToken(1, 1, time.Hour, key))
	if rec.Code != http.StatusOK {
		t.Fatalf("ожидался 200, получен %d", rec.Code)
	}
}

func TestDeniesWithoutToken(t *testing.T) {
	dir := setup(t)
	rec := doRequest(dir, "1", "master.m3u8", "")
	if rec.Code != http.StatusForbidden {
		t.Fatalf("ожидался 403, получен %d", rec.Code)
	}
}

func TestDeniesTokenForOtherLesson(t *testing.T) {
	dir := setup(t)
	// токен на урок 2, запрос к уроку 1
	rec := doRequest(dir, "1", "master.m3u8", makeToken(2, 1, time.Hour, key))
	if rec.Code != http.StatusForbidden {
		t.Fatalf("ожидался 403, получен %d", rec.Code)
	}
}

func TestDeniesPathTraversal(t *testing.T) {
	dir := setup(t)
	// попытка выйти за пределы каталога урока
	rec := doRequest(dir, "1", "..%2f..%2fetc%2fpasswd", makeToken(1, 1, time.Hour, key))
	if rec.Code == http.StatusOK {
		t.Fatal("обход каталога не должен возвращать 200")
	}
}
