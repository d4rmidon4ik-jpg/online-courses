"use strict";

// Базовый URL API: тот же origin, что и страница (через Nginx).
const API = "/api";
let accessToken = null;
let refreshToken = null;
let currentUser = null;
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
        currentUser = await apiFetch("/auth/me/");
        document.getElementById("user-info").textContent =
            `${currentUser.username} (${currentUser.role})`;
        document.getElementById("login-section").classList.add("hidden");
        document.getElementById("courses-section").classList.remove("hidden");
        loadCourses();
    } catch (e) {
        errEl.textContent = e.message;
    }
}

// ---------- Курсы ----------

async function loadCourses() {
    const container = document.getElementById("courses");
    container.textContent = "Загрузка…";
    const data = await apiFetch("/courses/");
    container.innerHTML = "";
    if (!data.results.length) {
        container.textContent = "Курсов пока нет.";
        return;
    }
    for (const course of data.results) {
        container.appendChild(renderCourse(course));
    }
}

function isOwner(course) {
    return currentUser && course.instructor === currentUser.username;
}

function renderCourse(course) {
    const owner = isOwner(course);
    const el = document.createElement("div");
    el.className = "course";

    const head = document.createElement("div");
    head.innerHTML = `
        <h3>${escapeHtml(course.title)} ${owner ? '<span class="badge">ваш курс</span>' : ""}</h3>
        <div class="instructor">Преподаватель: ${escapeHtml(course.instructor)}</div>
        <p>${escapeHtml(course.description || "")}</p>
    `;
    el.appendChild(head);

    // Студенту — запись на курс; владельцу — нет.
    if (!owner) {
        const enroll = document.createElement("button");
        enroll.textContent = "Записаться";
        enroll.addEventListener("click", () => enrollCourse(course.id));
        el.appendChild(enroll);
    }

    for (const module of course.modules) {
        const m = document.createElement("div");
        m.innerHTML = `<strong>${escapeHtml(module.title)}</strong>`;
        for (const lesson of module.lessons) {
            m.appendChild(renderLesson(lesson, owner));
        }
        el.appendChild(m);
    }
    return el;
}

function renderLesson(lesson, owner) {
    const el = document.createElement("div");
    el.className = "lesson";

    const title = document.createElement("span");
    title.textContent = lesson.title;
    el.appendChild(title);

    const actions = document.createElement("div");
    actions.className = "lesson-actions";

    const ready = lesson.video_status === "ready";

    // Кнопка просмотра — если видео готово (доступна и студенту, и владельцу).
    if (ready) {
        const watch = document.createElement("button");
        watch.textContent = "▶ Смотреть";
        watch.addEventListener("click", () => playLesson(lesson));
        actions.appendChild(watch);
    }

    if (owner) {
        actions.appendChild(renderUploadControl(lesson));
    } else if (!ready) {
        const status = document.createElement("span");
        status.className = "status";
        status.textContent = "видео: " + videoStatusLabel(lesson.video_status);
        actions.appendChild(status);
    }

    el.appendChild(actions);
    return el;
}

// Форма загрузки видео для преподавателя-владельца.
function renderUploadControl(lesson) {
    const wrap = document.createElement("div");
    wrap.className = "upload-row";

    const input = document.createElement("input");
    input.type = "file";
    input.accept = "video/*";

    const btn = document.createElement("button");
    btn.textContent = lesson.video_status === "ready" ? "Заменить" : "Загрузить";

    const status = document.createElement("span");
    status.className = "status";
    status.textContent = videoStatusLabel(lesson.video_status);

    btn.addEventListener("click", () =>
        uploadVideo(lesson.id, input, btn, status)
    );

    wrap.append(input, btn, status);
    return wrap;
}

function videoStatusLabel(s) {
    return {
        none: "видео не загружено",
        uploaded: "загружено",
        processing: "обрабатывается…",
        ready: "готово",
        failed: "ошибка обработки",
    }[s] || s;
}

async function enrollCourse(courseId) {
    try {
        await apiFetch(`/courses/${courseId}/enroll/`, { method: "POST" });
        alert("Вы записаны на курс");
    } catch (e) {
        alert("Ошибка: " + e.message);
    }
}

// ---------- Загрузка видео (преподаватель) ----------

async function uploadVideo(lessonId, input, btn, statusEl) {
    const file = input.files[0];
    if (!file) {
        alert("Выберите видеофайл");
        return;
    }
    const form = new FormData();
    form.append("video", file);

    btn.disabled = true;
    statusEl.textContent = "отправка…";
    try {
        await apiFetch(`/lessons/${lessonId}/video/`, {
            method: "POST",
            body: form,
        });
        statusEl.textContent = "обрабатывается…";
        await pollStatus(lessonId, statusEl);
    } catch (e) {
        statusEl.textContent = "ошибка: " + e.message;
    } finally {
        btn.disabled = false;
    }
}

// Опрос статуса урока, пока транскодер не закончит (callback меняет статус).
async function pollStatus(lessonId, statusEl, attempts = 60) {
    for (let i = 0; i < attempts; i++) {
        await sleep(1000);
        const lesson = await apiFetch(`/lessons/${lessonId}/`);
        statusEl.textContent = videoStatusLabel(lesson.video_status);
        if (lesson.video_status === "ready") {
            loadCourses(); // перерисуем — появится «▶ Смотреть»
            return;
        }
        if (lesson.video_status === "failed") return;
    }
    statusEl.textContent = "обработка затянулась — нажмите «Обновить»";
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

function sleep(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
}

// ---------- Инициализация ----------

document.getElementById("login-btn").addEventListener("click", login);
document.getElementById("close-player").addEventListener("click", closePlayer);
document.getElementById("refresh-btn").addEventListener("click", loadCourses);
