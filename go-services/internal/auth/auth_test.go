package auth

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"testing"
	"time"
)

const key = "test-key"

// makeToken повторяет схему выпуска токена на стороне Django.
func makeToken(c Claims, signingKey string) string {
	payload, _ := json.Marshal(c)
	payloadB64 := base64.RawURLEncoding.EncodeToString(payload)
	mac := hmac.New(sha256.New, []byte(signingKey))
	mac.Write([]byte(payloadB64))
	sig := base64.RawURLEncoding.EncodeToString(mac.Sum(nil))
	return payloadB64 + "." + sig
}

func TestVerifyValid(t *testing.T) {
	c := Claims{LessonID: 5, UserID: 9, Exp: time.Now().Add(time.Hour).Unix()}
	got, err := Verify(makeToken(c, key), key)
	if err != nil {
		t.Fatalf("ожидался валидный токен, ошибка: %v", err)
	}
	if got.LessonID != 5 || got.UserID != 9 {
		t.Fatalf("claims искажены: %+v", got)
	}
}

func TestVerifyExpired(t *testing.T) {
	c := Claims{LessonID: 1, UserID: 1, Exp: time.Now().Add(-time.Minute).Unix()}
	if _, err := Verify(makeToken(c, key), key); err != ErrExpired {
		t.Fatalf("ожидалась ErrExpired, получено: %v", err)
	}
}

func TestVerifyWrongKey(t *testing.T) {
	c := Claims{LessonID: 1, UserID: 1, Exp: time.Now().Add(time.Hour).Unix()}
	if _, err := Verify(makeToken(c, "other-key"), key); err != ErrSignature {
		t.Fatalf("ожидалась ErrSignature, получено: %v", err)
	}
}

func TestVerifyMalformed(t *testing.T) {
	if _, err := Verify("no-dot-here", key); err != ErrMalformed {
		t.Fatalf("ожидалась ErrMalformed, получено: %v", err)
	}
}

func TestVerifyTampered(t *testing.T) {
	c := Claims{LessonID: 1, UserID: 1, Exp: time.Now().Add(time.Hour).Unix()}
	tok := makeToken(c, key)
	// портим последний символ подписи
	tampered := tok[:len(tok)-1] + "X"
	if _, err := Verify(tampered, key); err == nil {
		t.Fatal("ожидалась ошибка для искажённого токена")
	}
}
