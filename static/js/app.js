(function () {
  "use strict";

  const csrf = window.__CSRF__ || "";

  function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return parts.pop().split(";").shift();
    return "";
  }

  const csrftoken = csrf || getCookie("csrftoken");

  async function apiPost(url, body) {
    const headers = {
      "Content-Type": "application/json",
      "X-CSRFToken": csrftoken,
    };
    const res = await fetch(url, {
      method: "POST",
      headers,
      credentials: "same-origin",
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || res.statusText);
    return data;
  }

  async function apiFormPost(url, formData) {
    const headers = { "X-CSRFToken": csrftoken };
    const res = await fetch(url, {
      method: "POST",
      headers,
      credentials: "same-origin",
      body: formData,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || res.statusText);
    return data;
  }

  async function apiGet(url) {
    const res = await fetch(url, { credentials: "same-origin" });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || res.statusText);
    return data;
  }

  /* ---------- Web Speech (TTS) ---------- */
  const speech = {
    preferredVoice: null,
    init() {
      const synth = window.speechSynthesis;
      if (!synth) return;
      const pick = () => {
        const voices = synth.getVoices() || [];
        const en = voices.find(
          (v) =>
            /en(-|_)IN|en(-|_)US|en(-|_)GB/i.test(v.lang) &&
            (/Google|Microsoft|Natural|Zira|Jenny|Samantha/i.test(v.name) ||
              v.localService === true)
        );
        this.preferredVoice = en || voices.find((v) => v.lang && v.lang.startsWith("en")) || null;
      };
      pick();
      if (typeof synth.onvoiceschanged !== "undefined") {
        synth.onvoiceschanged = pick;
      }
    },
    speak(text, opts) {
      const synth = window.speechSynthesis;
      if (!synth || !text) return;
      synth.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.rate = (opts && opts.rate) || 0.95;
      u.pitch = (opts && opts.pitch) || 1.02;
      u.volume = 1;
      if (this.preferredVoice) u.voice = this.preferredVoice;
      synth.speak(u);
    },
  };
  speech.init();

  /* ---------- Tabs ---------- */
  document.querySelectorAll(".tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.getAttribute("data-tab");
      document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      const panel = document.getElementById(`panel-${id}`);
      if (panel) panel.classList.add("active");
    });
  });

  /* ---------- EduGenie ---------- */
  const egFile = document.getElementById("eg-file");
  const egText = document.getElementById("eg-text");
  const egLang = document.getElementById("eg-lang");
  const egOcr = document.getElementById("eg-ocr");
  const egSimplify = document.getElementById("eg-simplify");
  const egStatus = document.getElementById("eg-status");
  const egOut = document.getElementById("eg-out");
  const egSpeak = document.getElementById("eg-speak");

  async function runOcrOnFile(file) {
    if (!file || !window.Tesseract) {
      egStatus.textContent = "Tesseract not loaded.";
      return;
    }
    egStatus.textContent = "Running OCR…";
    const { data } = await Tesseract.recognize(file, "eng", {
      logger: (m) => {
        if (m.status === "recognizing text") {
          egStatus.textContent = `OCR… ${Math.round(m.progress * 100)}%`;
        }
      },
    });
    egText.value = (data && data.text) || "";
    egStatus.textContent = "OCR done.";
  }

  egOcr.addEventListener("click", async () => {
    const f = egFile.files && egFile.files[0];
    if (!f) {
      egStatus.textContent = "Choose an image first.";
      return;
    }
    try {
      await runOcrOnFile(f);
    } catch (e) {
      egStatus.textContent = "OCR failed: " + (e && e.message ? e.message : e);
    }
  });

  egFile.addEventListener("change", () => {
    egStatus.textContent = "";
  });

  egSimplify.addEventListener("click", async () => {
    egStatus.textContent = "Simplifying…";
    try {
      const data = await apiPost("/api/simplify/", {
        text: egText.value,
        lang: egLang.value,
      });
      egOut.textContent = data.simplified || "";
      egStatus.textContent = "Done.";
    } catch (e) {
      egStatus.textContent = String(e.message || e);
    }
  });

  egSpeak.addEventListener("click", () => {
    speech.speak(egOut.textContent || egText.value, { rate: 0.92, pitch: 1.0 });
  });

  /* ---------- EduWeaver ---------- */
  const ewFile = document.getElementById("ew-file");
  const ewCaption = document.getElementById("ew-caption");
  const ewMap = document.getElementById("ew-map");
  const ewStatus = document.getElementById("ew-status");
  const ewPreview = document.getElementById("ew-preview");
  const ewConcepts = document.getElementById("ew-concepts");

  ewMap.addEventListener("click", async () => {
    const f = ewFile.files && ewFile.files[0];
    ewConcepts.innerHTML = "";
    ewPreview.innerHTML = "";
    if (!f) {
      ewStatus.textContent = "Upload a photo first.";
      return;
    }
    ewStatus.textContent = "OCR + mapping…";
    try {
      const url = URL.createObjectURL(f);
      const img = document.createElement("img");
      img.src = url;
      img.alt = "Uploaded preview";
      ewPreview.appendChild(img);

      let ocrText = "";
      if (window.Tesseract) {
        const { data } = await Tesseract.recognize(f, "eng");
        ocrText = (data && data.text) || "";
      }

      const fd = new FormData();
      fd.append("ocr_text", ocrText);
      fd.append("caption", ewCaption.value || "");
      const data = await apiFormPost("/api/concepts/", fd);
      ewStatus.textContent = "Mapped concepts.";
      (data.concepts || []).forEach((c) => {
        const li = document.createElement("li");
        li.textContent = `${c.topic} (${Math.round((c.confidence || 0) * 100)}%)`;
        ewConcepts.appendChild(li);
      });
    } catch (e) {
      ewStatus.textContent = String(e.message || e);
    }
  });

  /* ---------- Quiz / LBIS ---------- */
  const qzCorrect = document.getElementById("qz-correct");
  const qzWrong = document.getElementById("qz-wrong");
  const qzReset = document.getElementById("qz-reset");
  const lbisBanner = document.getElementById("lbis-banner");
  const lbisHint = document.getElementById("lbis-hint");
  const lbisSpeak = document.getElementById("lbis-speak");
  const qzMeta = document.getElementById("qz-meta");
  const TOPIC_ID = "demo-photosynthesis";

  function applyProgress(p) {
    if (!p) return;
    const tree = document.getElementById("tree-visual");
    const label = document.getElementById("tree-label");
    const pct = document.getElementById("tree-percent");
    if (tree) tree.setAttribute("data-stage", String(p.stage));
    if (label) label.textContent = p.label || "";
    if (pct) pct.textContent = String(p.percent ?? 0);
  }

  async function refreshProgress() {
    try {
      const data = await apiGet("/api/progress/");
      applyProgress(data.progress);
    } catch (_) {
      /* ignore */
    }
  }

  qzCorrect.addEventListener("click", async () => {
    try {
      const data = await apiPost("/api/quiz/answer/", {
        topic_id: TOPIC_ID,
        correct: true,
      });
      lbisBanner.classList.add("hidden");
      qzMeta.textContent = `LBIS active: ${data.lbis_active}. Streak: ${data.consecutive_wrong}.`;
      applyProgress(data.progress);
    } catch (e) {
      qzMeta.textContent = String(e.message || e);
    }
  });

  qzWrong.addEventListener("click", async () => {
    try {
      const data = await apiPost("/api/quiz/answer/", {
        topic_id: TOPIC_ID,
        correct: false,
      });
      if (data.lbis_active) {
        lbisBanner.classList.remove("hidden");
        lbisHint.textContent = data.support_hint || "";
      } else {
        lbisBanner.classList.add("hidden");
      }
      qzMeta.textContent = `Wrong streak: ${data.consecutive_wrong}.`;
      applyProgress(data.progress);
    } catch (e) {
      qzMeta.textContent = String(e.message || e);
    }
  });

  qzReset.addEventListener("click", async () => {
    try {
      await apiPost("/api/reset-topic/", { topic_id: TOPIC_ID });
      lbisBanner.classList.add("hidden");
      qzMeta.textContent = "Streak reset for demo topic.";
    } catch (e) {
      qzMeta.textContent = String(e.message || e);
    }
  });

  lbisSpeak.addEventListener("click", () => {
    const t =
      lbisHint.textContent ||
      "Take a breath. Read the question slowly. Picture one example from nature.";
    speech.speak(t, { rate: 0.88, pitch: 1.05 });
  });

  /* ---------- Companion ---------- */
  const chatLog = document.getElementById("chat-log");
  const chatMsg = document.getElementById("chat-msg");
  const chatSend = document.getElementById("chat-send");
  const chatSpeakLast = document.getElementById("chat-speak-last");
  let lastReply = "";

  function appendBubble(role, text) {
    const div = document.createElement("div");
    div.className = `bubble ${role === "user" ? "user" : "bot"}`;
    div.textContent = text;
    chatLog.appendChild(div);
    chatLog.scrollTop = chatLog.scrollHeight;
  }

  chatSend.addEventListener("click", async () => {
    const msg = chatMsg.value.trim();
    if (!msg) return;
    appendBubble("user", msg);
    chatMsg.value = "";
    try {
      const data = await apiPost("/api/companion/", { message: msg });
      lastReply = data.reply || "";
      appendBubble("bot", lastReply);
      chatSpeakLast.disabled = !lastReply;
    } catch (e) {
      appendBubble("bot", "Sorry — " + (e.message || e));
    }
  });

  chatSpeakLast.addEventListener("click", () => {
    speech.speak(lastReply, { rate: 0.9, pitch: 1.03 });
  });

  /* ---------- Growth tree ---------- */
  document.getElementById("tree-refresh").addEventListener("click", refreshProgress);

  /* ---------- Story ---------- */
  const storyTopic = document.getElementById("story-topic");
  const storyGo = document.getElementById("story-go");
  const storyOut = document.getElementById("story-out");
  const storySpeak = document.getElementById("story-speak");

  storyGo.addEventListener("click", async () => {
    storyOut.textContent = "Building…";
    storySpeak.disabled = true;
    try {
      const data = await apiPost("/api/story/", { topic: storyTopic.value });
      storyOut.textContent = data.story || "";
      storySpeak.disabled = !data.story;
    } catch (e) {
      storyOut.textContent = String(e.message || e);
    }
  });

  storySpeak.addEventListener("click", () => {
    speech.speak(storyOut.textContent, { rate: 0.9, pitch: 1.0 });
  });

  refreshProgress();
})();
