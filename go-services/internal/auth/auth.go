// Package auth проверяет подписанные токены доступа к видео.
//
// Формат токена идентичен тому, что выпускает Django (streaming/tokens.py):
// "<payload_b64url>.<sig_b64url>", где sig = HMAC-SHA256(payload_b64) на
// общем секрете. Проверка повторяет ту же схему, поэтому без действительного
// токена сегменты HLS не отдаются.
package auth

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"errors"
	"time"
)

// Claims — полезная нагрузка токена.
type Claims struct {
	LessonID int   `json:"lid"`
	UserID   int   `json:"uid"`
	Exp      int64 `json:"exp"`
}

var (
	// ErrMalformed — токен не соответствует формату "payload.sig".
	ErrMalformed = errors.New("malformed token")
	// ErrSignature — подпись не совпала с ожидаемой.
	ErrSignature = errors.New("invalid signature")
	// ErrExpired — срок действия токена истёк.
	ErrExpired = errors.New("token expired")
)

// Verify проверяет подпись и срок действия, возвращая разобранные claims.
func Verify(token, signingKey string) (Claims, error) {
	var claims Claims

	dot := -1
	for i := 0; i < len(token); i++ {
		if token[i] == '.' {
			dot = i
			break
		}
	}
	if dot < 0 || dot == len(token)-1 {
		return claims, ErrMalformed
	}
	payloadB64 := token[:dot]
	sigB64 := token[dot+1:]

	expected := sign([]byte(payloadB64), signingKey)
	got, err := base64.RawURLEncoding.DecodeString(sigB64)
	if err != nil {
		return claims, ErrMalformed
	}
	if !hmac.Equal(expected, got) {
		return claims, ErrSignature
	}

	payload, err := base64.RawURLEncoding.DecodeString(payloadB64)
	if err != nil {
		return claims, ErrMalformed
	}
	if err := json.Unmarshal(payload, &claims); err != nil {
		return claims, ErrMalformed
	}
	if time.Now().Unix() > claims.Exp {
		return claims, ErrExpired
	}
	return claims, nil
}

func sign(payload []byte, key string) []byte {
	mac := hmac.New(sha256.New, []byte(key))
	mac.Write(payload)
	return mac.Sum(nil)
}
