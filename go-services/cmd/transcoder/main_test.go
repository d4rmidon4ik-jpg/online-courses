package main

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"testing"
)

func TestSignCallbackMatchesHMAC(t *testing.T) {
	secret := "shared"
	ts := "1700000000"
	body := []byte(`{"lesson_id":1,"status":"ready"}`)

	got := signCallback(secret, ts, body)

	mac := hmac.New(sha256.New, []byte(secret))
	mac.Write([]byte(ts + "."))
	mac.Write(body)
	want := hex.EncodeToString(mac.Sum(nil))

	if got != want {
		t.Fatalf("подпись не совпала: got %s want %s", got, want)
	}
}

func TestSignCallbackChangesWithBody(t *testing.T) {
	a := signCallback("k", "1", []byte("a"))
	b := signCallback("k", "1", []byte("b"))
	if a == b {
		t.Fatal("подпись не зависит от тела")
	}
}

func TestSignCallbackChangesWithTimestamp(t *testing.T) {
	a := signCallback("k", "1", []byte("x"))
	b := signCallback("k", "2", []byte("x"))
	if a == b {
		t.Fatal("подпись не зависит от метки времени")
	}
}
