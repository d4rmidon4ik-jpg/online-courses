// Package metrics — простые потокобезопасные счётчики в формате Prometheus.
package metrics

import (
	"fmt"
	"net/http"
	"sync/atomic"
)

var (
	segmentsServed atomic.Int64
	playlistServed atomic.Int64
	denied         atomic.Int64
	transcodeOK    atomic.Int64
	transcodeFail  atomic.Int64
)

// IncSegment учитывает отданный сегмент .ts.
func IncSegment() { segmentsServed.Add(1) }

// IncPlaylist учитывает отданный плейлист .m3u8.
func IncPlaylist() { playlistServed.Add(1) }

// IncDenied учитывает отказ в доступе (невалидный токен).
func IncDenied() { denied.Add(1) }

// IncTranscodeOK учитывает успешный транскодинг.
func IncTranscodeOK() { transcodeOK.Add(1) }

// IncTranscodeFail учитывает неудачный транскодинг.
func IncTranscodeFail() { transcodeFail.Add(1) }

// Handler отдаёт метрики в текстовом формате Prometheus.
func Handler(w http.ResponseWriter, _ *http.Request) {
	w.Header().Set("Content-Type", "text/plain; version=0.0.4")
	fmt.Fprintf(w, "# HELP hls_segments_total Отдано сегментов HLS\n")
	fmt.Fprintf(w, "# TYPE hls_segments_total counter\n")
	fmt.Fprintf(w, "hls_segments_total %d\n", segmentsServed.Load())
	fmt.Fprintf(w, "# HELP hls_playlists_total Отдано плейлистов\n")
	fmt.Fprintf(w, "# TYPE hls_playlists_total counter\n")
	fmt.Fprintf(w, "hls_playlists_total %d\n", playlistServed.Load())
	fmt.Fprintf(w, "# HELP hls_denied_total Отказов по токену\n")
	fmt.Fprintf(w, "# TYPE hls_denied_total counter\n")
	fmt.Fprintf(w, "hls_denied_total %d\n", denied.Load())
	fmt.Fprintf(w, "# HELP transcode_ok_total Успешных транскодингов\n")
	fmt.Fprintf(w, "# TYPE transcode_ok_total counter\n")
	fmt.Fprintf(w, "transcode_ok_total %d\n", transcodeOK.Load())
	fmt.Fprintf(w, "# HELP transcode_fail_total Неудачных транскодингов\n")
	fmt.Fprintf(w, "# TYPE transcode_fail_total counter\n")
	fmt.Fprintf(w, "transcode_fail_total %d\n", transcodeFail.Load())
}
