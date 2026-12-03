/* ============================================================
   interview.js — Interview Room Controller
   
   Manages:
   - Question navigation (one at a time)
   - Text and Voice answer modes
   - Speech-to-Text (Web Speech API)
   - Text-to-Speech (interviewer reads questions)
   - AJAX answer submission to Flask
   - Displaying evaluation results
   - Session completion
   ============================================================ */

"use strict";

// ── State ─────────────────────────────────────────────────────
const Interview = {
  id:            "",
  questions:     [],
  currentIndex:  0,
  answers:       {},        // question_id → { text, type }
  evaluations:   {},        // question_id → evaluation object
  answerMode:    "typed",   // "typed" | "voice"
  ttsEnabled:    true,
  isSpeaking:    false,
  isRecording:   false,
  recognition:   null,
  synth:         window.speechSynthesis,
};

// ── DOM References ────────────────────────────────────────────
const DOM = {
  questionNumber:   () => document.getElementById("questionNumber"),
  questionText:     () => document.getElementById("questionText"),
  progressFill:     () => document.getElementById("progressFill"),
  progressLabel:    () => document.getElementById("progressLabel"),
  answerTextarea:   () => document.getElementById("answerTextarea"),
  voiceTranscript:  () => document.getElementById("voiceTranscript"),
  micButton:        () => document.getElementById("micButton"),
  micStatus:        () => document.getElementById("micStatus"),
  evalPanel:        () => document.getElementById("evalPanel"),
  submitBtn:        () => document.getElementById("submitBtn"),
  nextBtn:          () => document.getElementById("nextBtn"),
  prevBtn:          () => document.getElementById("prevBtn"),
  finishBtn:        () => document.getElementById("finishBtn"),
  typedPane:        () => document.getElementById("typedPane"),
  voicePane:        () => document.getElementById("voicePane"),
  interviewerAvatar:() => document.getElementById("interviewerAvatar"),
  ttsToggle:        () => document.getElementById("ttsToggle"),
};

// ── Initialise ────────────────────────────────────────────────
function initInterview(interviewId, questions) {
  Interview.id        = interviewId;
  Interview.questions = questions;
  Interview.currentIndex = 0;

  // Init speech recognition
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (SpeechRec) {
    Interview.recognition = new SpeechRec();
    Interview.recognition.continuous    = true;
    Interview.recognition.interimResults = true;
    Interview.recognition.lang          = "en-US";

    Interview.recognition.onresult = (e) => {
      let transcript = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        transcript += e.results[i][0].transcript;
      }
      if (DOM.voiceTranscript()) {
        DOM.voiceTranscript().textContent = transcript;
      }
      // Store final result
      if (e.results[e.results.length - 1].isFinal) {
        const existingText = DOM.voiceTranscript().textContent || "";
        DOM.voiceTranscript().textContent = existingText;
      }
    };

    Interview.recognition.onerror = (e) => {
      console.warn("Speech recognition error:", e.error);
      stopRecording();
      showToast("Microphone error: " + e.error, "error");
    };

    Interview.recognition.onend = () => {
      if (Interview.isRecording) stopRecording();
    };
  } else {
    // Hide voice tab if not supported
    document.querySelectorAll(".mode-tab[data-mode='voice']")
      .forEach(t => {
        t.style.opacity = "0.4";
        t.title = "Voice not supported in this browser";
      });
  }

  renderQuestion();
}

// ── Render Current Question ───────────────────────────────────
function renderQuestion() {
  const q = Interview.questions[Interview.currentIndex];
  if (!q) return;

  const total = Interview.questions.length;
  const num   = Interview.currentIndex + 1;

  // Question text
  if (DOM.questionNumber()) DOM.questionNumber().textContent = `Q${num}`;
  if (DOM.questionText())   DOM.questionText().textContent   = q.question_text;

  // Progress bar
  const pct = (num / total) * 100;
  if (DOM.progressFill())  DOM.progressFill().style.width = pct + "%";
  if (DOM.progressLabel()) DOM.progressLabel().textContent = `${num} / ${total}`;

  // Restore any previous answer
  const saved = Interview.answers[q.question_id];
  if (DOM.answerTextarea()) DOM.answerTextarea().value = saved?.text || "";
  if (DOM.voiceTranscript()) DOM.voiceTranscript().textContent = saved?.voice || "";

  // Show/hide evaluation panel
  const ev = Interview.evaluations[q.question_id];
  if (ev) {
    renderEvaluation(ev);
    DOM.evalPanel()?.classList.remove("hidden");
    DOM.submitBtn()?.classList.add("hidden");
  } else {
    DOM.evalPanel()?.classList.add("hidden");
    DOM.submitBtn()?.classList.remove("hidden");
  }

  // Navigation buttons
  updateNavButtons();

  // TTS: read the question aloud
  if (Interview.ttsEnabled) {
    speakQuestion(q.question_text);
  }
}

// ── Answer Mode Switch ────────────────────────────────────────
function switchMode(mode) {
  Interview.answerMode = mode;

  document.querySelectorAll(".mode-tab").forEach(t => {
    t.classList.toggle("active", t.dataset.mode === mode);
  });

  if (DOM.typedPane()) DOM.typedPane().classList.toggle("hidden", mode !== "typed");
  if (DOM.voicePane()) DOM.voicePane().classList.toggle("hidden", mode !== "voice");

  if (mode === "voice" && Interview.isRecording) stopRecording();
}

// ── Submit Answer ─────────────────────────────────────────────
async function submitAnswer() {
  const q = Interview.questions[Interview.currentIndex];
  if (!q) return;

  let answer = "";
  let answerType = Interview.answerMode;

  if (Interview.answerMode === "typed") {
    answer = DOM.answerTextarea()?.value.trim() || "";
  } else {
    answer = DOM.voiceTranscript()?.textContent.trim() || "";
    if (Interview.isRecording) stopRecording();
  }

  // Save locally
  if (Interview.answerMode === "typed") {
    Interview.answers[q.question_id] = { text: answer, type: "typed" };
  } else {
    Interview.answers[q.question_id] = { voice: answer, type: "voice" };
  }

  // Show loading on button
  const btn = DOM.submitBtn();
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner" style="width:18px;height:18px;border-width:2px"></span> Evaluating…`;
  }

  try {
    const res = await fetch(`/interview/${Interview.id}/answer`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({
        question_id: q.question_id,
        answer,
        answer_type: answerType,
      }),
    });

    const data = await res.json();

    if (!data.success) {
      showToast("Evaluation failed: " + (data.error || "Unknown error"), "error");
    } else {
      Interview.evaluations[q.question_id] = data.evaluation;
      renderEvaluation(data.evaluation);
      DOM.evalPanel()?.classList.remove("hidden");
      if (btn) btn.classList.add("hidden");
      updateNavButtons();
    }
  } catch (err) {
    showToast("Network error. Please try again.", "error");
  } finally {
    if (btn) btn.disabled = false;
  }
}

// ── Render Evaluation Panel ───────────────────────────────────
function renderEvaluation(ev) {
  const panel = DOM.evalPanel();
  if (!panel) return;

  const scores = [
    { label: "Technical",     value: ev.technical_score },
    { label: "Communication", value: ev.communication_score },
    { label: "Confidence",    value: ev.confidence_score },
    { label: "Overall",       value: ev.overall_score },
  ];

  const scoresHtml = scores.map(s => `
    <div class="eval-score-item">
      <span class="eval-score-number" style="color:${scoreColor(s.value)}">${s.value}</span>
      <span class="eval-score-label">${s.label}</span>
    </div>
  `).join("");

  const strengthsHtml = (ev.strengths || []).map(s =>
    `<li><span class="icon text-green">✓</span> ${s}</li>`
  ).join("") || "<li>—</li>";

  const improvementsHtml = (ev.improvements || []).map(s =>
    `<li><span class="icon text-orange">→</span> ${s}</li>`
  ).join("") || "<li>—</li>";

  panel.innerHTML = `
    <div class="eval-scores-grid">${scoresHtml}</div>

    <div class="feedback-text">${ev.feedback || "No feedback available."}</div>

    <div class="grid-2 gap-2">
      <div>
        <h4 class="text-green mb-1" style="font-size:0.85rem">✓ Strengths</h4>
        <ul class="eval-list">${strengthsHtml}</ul>
      </div>
      <div>
        <h4 class="text-orange mb-1" style="font-size:0.85rem">→ Improvements</h4>
        <ul class="eval-list">${improvementsHtml}</ul>
      </div>
    </div>

    ${ev.ideal_answer_hints ? `
      <div class="mt-2" style="padding:0.75rem;background:rgba(59,130,246,0.06);
           border-radius:8px;border-left:3px solid var(--accent)">
        <p style="font-size:0.8rem;color:var(--text-muted);font-weight:700;
                  text-transform:uppercase;letter-spacing:0.05em;margin-bottom:4px">
          Key Points for Ideal Answer
        </p>
        <p style="font-size:0.875rem;color:var(--text-secondary)">${ev.ideal_answer_hints}</p>
      </div>
    ` : ""}
  `;
}

// ── Navigation ────────────────────────────────────────────────
function goNext() {
  if (Interview.currentIndex < Interview.questions.length - 1) {
    Interview.currentIndex++;
    renderQuestion();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
}

function goPrev() {
  if (Interview.currentIndex > 0) {
    Interview.currentIndex--;
    renderQuestion();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
}

function updateNavButtons() {
  const n     = Interview.questions.length;
  const idx   = Interview.currentIndex;
  const allDone = n > 0 && Object.keys(Interview.evaluations).length === n;

  if (DOM.prevBtn()) DOM.prevBtn().disabled = (idx === 0);

  const isLast = (idx === n - 1);
  const hasEval = !!Interview.evaluations[Interview.questions[idx]?.question_id];

  if (DOM.nextBtn()) {
    DOM.nextBtn().classList.toggle("hidden", isLast);
    DOM.nextBtn().disabled = !hasEval;
  }

  if (DOM.finishBtn()) {
    DOM.finishBtn().classList.toggle("hidden", !allDone);
  }
}

// ── Finish Interview ──────────────────────────────────────────
async function finishInterview() {
  const btn = DOM.finishBtn();
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner" style="width:18px;height:18px;border-width:2px"></span> Finishing…`;
  }

  try {
    const res = await fetch(`/interview/${Interview.id}/complete`, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
    });
    const data = await res.json();

    if (data.success) {
      showToast("Interview completed! Redirecting to results…", "success");
      setTimeout(() => {
        window.location.href = `/interview/${Interview.id}/results`;
      }, 1500);
    } else {
      showToast("Could not complete interview: " + (data.error || ""), "error");
      if (btn) btn.disabled = false;
    }
  } catch (err) {
    showToast("Network error.", "error");
    if (btn) btn.disabled = false;
  }
}

// ── Text-to-Speech ────────────────────────────────────────────
function speakQuestion(text) {
  if (!Interview.synth || !Interview.ttsEnabled) return;
  Interview.synth.cancel();

  const utt = new SpeechSynthesisUtterance(text);
  utt.rate  = 0.9;
  utt.pitch = 1.0;
  utt.lang  = "en-US";

  // Pick a voice
  const voices = Interview.synth.getVoices();
  const preferred = voices.find(v => v.name.includes("Google") && v.lang === "en-US")
                  || voices.find(v => v.lang === "en-US")
                  || voices[0];
  if (preferred) utt.voice = preferred;

  utt.onstart = () => {
    Interview.isSpeaking = true;
    DOM.interviewerAvatar()?.classList.add("interviewer-speaking");
  };
  utt.onend = () => {
    Interview.isSpeaking = false;
    DOM.interviewerAvatar()?.classList.remove("interviewer-speaking");
  };

  Interview.synth.speak(utt);
}

function toggleTTS() {
  Interview.ttsEnabled = !Interview.ttsEnabled;
  const toggle = DOM.ttsToggle();
  if (toggle) {
    toggle.textContent = Interview.ttsEnabled ? "🔊 Voice On" : "🔇 Voice Off";
  }
  if (!Interview.ttsEnabled) {
    Interview.synth?.cancel();
    DOM.interviewerAvatar()?.classList.remove("interviewer-speaking");
  }
}

// ── Speech-to-Text ────────────────────────────────────────────
function toggleRecording() {
  if (Interview.isRecording) {
    stopRecording();
  } else {
    startRecording();
  }
}

function startRecording() {
  if (!Interview.recognition) {
    showToast("Speech recognition not supported in this browser.", "warning");
    return;
  }
  try {
    DOM.voiceTranscript().textContent = "";
    Interview.recognition.start();
    Interview.isRecording = true;
    DOM.micButton()?.classList.add("recording");
    if (DOM.micStatus()) DOM.micStatus().textContent = "Recording… speak now";
    DOM.micStatus()?.classList.add("active");
  } catch (e) {
    console.warn("Could not start recording:", e);
  }
}

function stopRecording() {
  try { Interview.recognition?.stop(); } catch(e) {}
  Interview.isRecording = false;
  DOM.micButton()?.classList.remove("recording");
  if (DOM.micStatus()) DOM.micStatus().textContent = "Click mic to start recording";
  DOM.micStatus()?.classList.remove("active");
}
