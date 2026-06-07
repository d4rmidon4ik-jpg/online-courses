"use strict";

// Базовый URL API: тот же origin, что и страница (через Nginx).
const API = "/api";
let accessToken = null;
let refreshToken = null;
let currentHls = null;

// ---------- Вспомогательные функции HTTP ----------

async function apiFetch(path, options = {}, _retried = false) {
    const headers = options.headers || {};
    if (accessToken) headers["Authorization"] = "Bearer " + accessToken;
    if (options.body && !(options.body instanceof FormData)) {
        headers["Content-Type"] = "application/json";
    }
    const resp = await fetch(API + path, { ...options, headers });

    // Истёкший access-токен — пробуем обновить через refresh и повторить раз.
    if (resp.status === 401 && !_retried && refreshToken) {
        if (await refreshAccess()) {
            return apiFetch(path, options, true);
        }
    }
    if (!resp.ok) {
        const text = await resp.text();
        throw new Error(`${resp.status}: ${text}`);
    }
    return resp.status === 204 ? null : resp.json();
}

async function refreshAccess() {
    try {
        const resp = await fetch(API + "/auth/token/refresh/", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ refresh: refreshToken }),
        });
        if (!resp.ok) return false;
        accessToken = (await resp.json()).access;
        return true;
    } catch {
        return false;
    }
}

// ---------- Аутентификация ----------

async function login() {
    const username = document.getElementById("username").value;
    const password = document.getElementById("password").value;
    const errEl = document.getElementById("login-error");
    errEl.textContent = "";
    try {
        const resp = await fetch(API + "/auth/token/", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username, password }),
        });
        if (!resp.ok) throw new Error("Неверный логин или пароль");
        const data = await resp.json();
        accessToken = data.access;
        refreshToken = data.refresh;
        const me = await apiFetch("/auth/me/");
        document.getElementById("user-info").textContent =
            `${me.username} (${me.role})`;
        document.getElementById("login-section").classList.add("hidden");
        document.getElementById("courses-section").classList.remove("hidden");
        loadCourses();
    } catch (e) {
        errEl.textContent = e.message;
    }
}

// ---------- Курсы ----------

async function loadCourses() {
    const data = await apiFetch("/courses/");
    const container = document.getElementById("courses");
    container.innerHTML = "";
    for (const course of data.results) {
        container.appendChild(renderCourse(course));
    }
}

function renderCourse(course) {
    const el = document.createElement("div");
    el.className = "course";
    el.innerHTML = `
        <h3>${escapeHtml(course.title)}</h3>
        <div class="instructor">Преподаватель: ${escapeHtml(course.instructor)}</div>
        <p>${escapeHtml(course.description || "")}</p>
        <button data-enroll="${course.id}">Записаться</button>
    `;
    el.querySelector("[data-enroll]").addEventListener("click", () =>
        enroll(course.id)
    );
    for (const module of course.modules) {
        const m = document.createElement("div");
        m.innerHTML = `<strong>${escapeHtml(module.title)}</strong>`;
        for (const lesson of module.lessons) {
            m.appendChild(renderLesson(lesson));
        }
        el.appendChild(m);
    }
    return el;
}

function renderLesson(lesson) {
    const el = document.createElement("div");
    el.className = "lesson";
    const ready = lesson.video_status === "ready";
    el.innerHTML = `
        <span>${escapeHtml(lesson.title)}</span>
        <span class="status">${ready ? "" : "видео: " + lesson.video_status}</span>
    `;
    if (ready) {
        const btn = document.createElement("button");
        btn.textContent = "▶ Смотреть";
        btn.addEventListener("click", () => playLesson(lesson));
        el.appendChild(btn);
    }
    return el;
}

async function enroll(courseId) {
    try {
        await apiFetch(`/courses/${courseId}/enroll/`, { method: "POST" });
        alert("Вы записаны на курс");
    } catch (e) {
        alert("Ошибка: " + e.message);
    }
}

// ---------- Плеер ----------

async function playLesson(lesson) {
    try {
        const info = await apiFetch(`/lessons/${lesson.id}/playback/`);
        startPlayer(lesson.title, info.playlist_url, info.token);
    } catch (e) {
        alert("Не удалось получить доступ к видео: " + e.message);
    }
}

function startPlayer(title, playlistUrl, token) {
    document.getElementById("player-section").classList.remove("hidden");
    document.getElementById("player-title").textContent = title;
    const video = document.getElementById("video");
    const statusEl = document.getElementById("player-status");
    const qualitySel = document.getElementById("quality");

    if (currentHls) currentHls.destroy();

    if (window.Hls && Hls.isSupported()) {
        // Токен передаётся в заголовке Authorization для КАЖДОГО запроса
        // (плейлисты и сегменты) — так Go-сервис контролирует доступ.
        const hls = new Hls({
            xhrSetup: (xhr) => {
                xhr.setRequestHeader("Authorization", "Bearer " + token);
            },
        });
        currentHls = hls;
        hls.loadSource(playlistUrl);
        hls.attachMedia(video);
        hls.on(Hls.Events.MANIFEST_PARSED, (_e, data) => {
            qualitySel.innerHTML =
                '<option value="-1">Авто (адаптивно)</option>';
            data.levels.forEach((lvl, i) => {
                const opt = document.createElement("option");
                opt.value = i;
                opt.textContent = `${lvl.height}p`;
                qualitySel.appendChild(opt);
            });
            video.play();
        });
        hls.on(Hls.Events.LEVEL_SWITCHED, (_e, data) => {
            statusEl.textContent =
                "Текущее качество: " + hls.levels[data.level].height + "p";
        });
        qualitySel.onchange = () => {
            hls.currentLevel = parseInt(qualitySel.value, 10);
        };
    } else {
        statusEl.textContent = "HLS не поддерживается этим браузером.";
    }
}

function closePlayer() {
    if (currentHls) {
        currentHls.destroy();
        currentHls = null;
    }
    document.getElementById("video").pause();
    document.getElementById("player-section").classList.add("hidden");
}

// ---------- Утилиты ----------

function escapeHtml(s) {
    const div = document.createElement("div");
    div.textContent = s;
    return div.innerHTML;
}

// ---------- Инициализация ----------

document.getElementById("login-btn").addEventListener("click", login);
document.getElementById("close-player").addEventListener("click", closePlayer);
