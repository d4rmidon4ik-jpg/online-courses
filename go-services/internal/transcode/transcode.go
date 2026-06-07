// Package transcode превращает исходное видео в адаптивный HLS (несколько
// битрейтов) с помощью ffmpeg.
package transcode

import (
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
)

// Rendition — один вариант качества.
type Rendition struct {
	Name      string // подкаталог (360p/720p/1080p)
	Height    int
	VBitrate  string // целевой битрейт видео
	MaxRate   string
	BufSize   string
	Bandwidth int    // для master.m3u8 (видео+аудио, бит/с)
	Width     int    // ориентировочная ширина для RESOLUTION
}

// DefaultRenditions — три уровня качества (адаптивный битрейт).
var DefaultRenditions = []Rendition{
	{"360p", 360, "800k", "856k", "1200k", 928000, 640},
	{"720p", 720, "2800k", "2996k", "4200k", 3128000, 1280},
	{"1080p", 1080, "5000k", "5350k", "7500k", 5600000, 1920},
}

// Result — итог обработки.
type Result struct {
	DurationSeconds int      `json:"duration_seconds"`
	Renditions      []string `json:"renditions"`
	MasterPlaylist  string   `json:"master_playlist"`
}

// Transcode обрабатывает sourcePath и пишет HLS в hlsDir/<lessonID>/.
func Transcode(hlsDir string, lessonID int, sourcePath string) (Result, error) {
	var res Result
	if _, err := os.Stat(sourcePath); err != nil {
		return res, fmt.Errorf("исходный файл недоступен: %w", err)
	}

	outRoot := filepath.Join(hlsDir, strconv.Itoa(lessonID))
	if err := os.MkdirAll(outRoot, 0o755); err != nil {
		return res, fmt.Errorf("не удалось создать каталог: %w", err)
	}

	for _, r := range DefaultRenditions {
		if err := transcodeRendition(outRoot, sourcePath, r); err != nil {
			return res, fmt.Errorf("рендишн %s: %w", r.Name, err)
		}
		res.Renditions = append(res.Renditions, r.Name)
	}

	master := filepath.Join(outRoot, "master.m3u8")
	if err := writeMaster(master, DefaultRenditions); err != nil {
		return res, fmt.Errorf("master.m3u8: %w", err)
	}
	res.MasterPlaylist = master
	res.DurationSeconds = probeDuration(sourcePath)
	return res, nil
}

func transcodeRendition(outRoot, src string, r Rendition) error {
	dir := filepath.Join(outRoot, r.Name)
	if err := os.MkdirAll(dir, 0o755); err != nil {
		return err
	}
	args := []string{
		"-y", "-i", src,
		// min(ih,H) не даёт апскейлить исходник меньше целевой высоты;
		// запятая внутри min() экранируется, чтобы не разорвать фильтр.
		"-vf", fmt.Sprintf("scale=-2:min(ih\\,%d)", r.Height),
		"-c:v", "libx264", "-profile:v", "main", "-preset", "veryfast",
		"-b:v", r.VBitrate, "-maxrate", r.MaxRate, "-bufsize", r.BufSize,
		"-c:a", "aac", "-b:a", "128k", "-ac", "2",
		"-f", "hls", "-hls_time", "4", "-hls_playlist_type", "vod",
		"-hls_segment_filename", filepath.Join(dir, "seg_%03d.ts"),
		filepath.Join(dir, "index.m3u8"),
	}
	cmd := exec.Command("ffmpeg", args...)
	out, err := cmd.CombinedOutput()
	if err != nil {
		return fmt.Errorf("ffmpeg: %w: %s", err, lastLines(string(out), 5))
	}
	return nil
}

// writeMaster формирует master-плейлист со ссылками на варианты качества.
func writeMaster(path string, rends []Rendition) error {
	var b strings.Builder
	b.WriteString("#EXTM3U\n#EXT-X-VERSION:3\n")
	for _, r := range rends {
		b.WriteString(fmt.Sprintf(
			"#EXT-X-STREAM-INF:BANDWIDTH=%d,RESOLUTION=%dx%d\n",
			r.Bandwidth, r.Width, r.Height,
		))
		b.WriteString(fmt.Sprintf("%s/index.m3u8\n", r.Name))
	}
	return os.WriteFile(path, []byte(b.String()), 0o644)
}

// probeDuration возвращает длительность в секундах (0 при ошибке).
func probeDuration(src string) int {
	cmd := exec.Command(
		"ffprobe", "-v", "error",
		"-show_entries", "format=duration",
		"-of", "default=noprint_wrappers=1:nokey=1", src,
	)
	out, err := cmd.Output()
	if err != nil {
		return 0
	}
	f, err := strconv.ParseFloat(strings.TrimSpace(string(out)), 64)
	if err != nil {
		return 0
	}
	return int(f)
}

func lastLines(s string, n int) string {
	lines := strings.Split(strings.TrimSpace(s), "\n")
	if len(lines) > n {
		lines = lines[len(lines)-n:]
	}
	return strings.Join(lines, " | ")
}
