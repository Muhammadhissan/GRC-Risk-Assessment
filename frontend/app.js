// ---------- Matrix rain background ----------
(function matrixRain() {
  const canvas = document.getElementById("matrixCanvas");
  const ctx = canvas.getContext("2d");
  function resize() {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
  }
  resize();
  window.addEventListener("resize", resize);

  const chars = "01ABCDEF{}[]<>/$#GRCISO27001SECURE".split("");
  const fontSize = 14;
  let columns = Math.floor(canvas.width / fontSize);
  let drops = new Array(columns).fill(1);

  function draw() {
    ctx.fillStyle = "rgba(13, 15, 16, 0.08)";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = "#3ddc97";
    ctx.font = fontSize + "px monospace";
    for (let i = 0; i < drops.length; i++) {
      const text = chars[Math.floor(Math.random() * chars.length)];
      ctx.fillText(text, i * fontSize, drops[i] * fontSize);
      if (drops[i] * fontSize > canvas.height && Math.random() > 0.975) {
        drops[i] = 0;
      }
      drops[i]++;
    }
  }
  setInterval(draw, 50);
})();

// ---------- Boot sequence ----------
(function bootSequence() {
  const bootOverlay = document.getElementById("bootOverlay");
  const bootText = document.getElementById("bootText");
  const lines = [
    "> INITIALIZING GRC RISK ASSESSMENT ENGINE...",
    "> LOADING ISO/IEC 27001 ANNEX A CONTROL SET...",
    "> CONNECTING TO AI COMPLIANCE ENGINE [GROQ::LLAMA-3.1]...",
    "> ACCESS GRANTED.",
    "",
    "  OPERATOR : MUHAMMAD HISSAN",
    "  UNIT     : PAF-IAST — B.Sc CYBERSECURITY",
    "  STATUS   : SYSTEM READY",
  ];

  let lineIndex = 0;
  let charIndex = 0;
  let output = "";

  function typeNext() {
    if (lineIndex >= lines.length) {
      bootText.innerHTML = output + '<span class="boot-cursor">&nbsp;</span>';
      setTimeout(() => bootOverlay.classList.add("boot-done"), 700);
      return;
    }
    const currentLine = lines[lineIndex];
    if (charIndex < currentLine.length) {
      output += currentLine[charIndex];
      charIndex++;
      bootText.innerHTML = output + '<span class="boot-cursor">&nbsp;</span>';
      setTimeout(typeNext, 18);
    } else {
      output += "\n";
      lineIndex++;
      charIndex = 0;
      setTimeout(typeNext, 120);
    }
  }
  typeNext();
})();

const API_BASE = "http://127.0.0.1:8000";


const fileInput = document.getElementById("fileInput");
const dropzone = document.getElementById("dropzone");
const dropzoneText = document.getElementById("dropzoneText");
const fileNameLabel = document.getElementById("fileName");
const analyzeBtn = document.getElementById("analyzeBtn");
const statusBar = document.getElementById("statusBar");
const statusText = document.getElementById("statusText");
const resultsSection = document.getElementById("resultsSection");
const resultsBody = document.getElementById("resultsBody");
const scoreValue = document.getElementById("scoreValue");
const scoreRing = document.getElementById("scoreRing");
const scoreFile = document.getElementById("scoreFile");
const exportBtn = document.getElementById("exportBtn");

const modalBackdrop = document.getElementById("modalBackdrop");
const modalClose = document.getElementById("modalClose");
const modalTitle = document.getElementById("modalTitle");
const modalStatus = document.getElementById("modalStatus");
const modalEvidence = document.getElementById("modalEvidence");
const modalGap = document.getElementById("modalGap");
const modalFix = document.getElementById("modalFix");

let selectedFile = null;

fileInput.addEventListener("change", () => {
  if (fileInput.files.length) {
    selectedFile = fileInput.files[0];
    fileNameLabel.textContent = selectedFile.name;
    dropzoneText.textContent = "File ready:";
    analyzeBtn.disabled = false;
  }
});

["dragover", "dragenter"].forEach((evt) =>
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.style.borderColor = "var(--accent)";
  })
);
["dragleave", "drop"].forEach((evt) =>
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.style.borderColor = "var(--border)";
  })
);
dropzone.addEventListener("drop", (e) => {
  if (e.dataTransfer.files.length) {
    fileInput.files = e.dataTransfer.files;
    fileInput.dispatchEvent(new Event("change"));
  }
});

analyzeBtn.addEventListener("click", async () => {
  if (!selectedFile) return;

  resultsSection.classList.add("hidden");
  statusBar.classList.remove("hidden");
  analyzeBtn.disabled = true;
  statusText.textContent = "Analyzing document against ISO 27001 controls... this can take 15-30s.";

  const formData = new FormData();
  formData.append("file", selectedFile);

  try {
    const res = await fetch(`${API_BASE}/api/analyze`, {
      method: "POST",
      body: formData,
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Analysis failed.");
    }

    const data = await res.json();
    renderResults(data);
  } catch (err) {
    statusText.textContent = `Error: ${err.message}`;
    analyzeBtn.disabled = false;
    return;
  }

  statusBar.classList.add("hidden");
  analyzeBtn.disabled = false;
});

function renderResults(data) {
  resultsSection.classList.remove("hidden");
  scoreFile.textContent = `${data.filename} · analyzed ${new Date(data.timestamp).toLocaleString()}`;
  scoreValue.textContent = `${data.overall_score}%`;
  scoreRing.style.background = `conic-gradient(var(--accent) ${data.overall_score}%, var(--panel-2) 0%)`;

  resultsBody.innerHTML = "";
  data.results.forEach((r) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><span class="control-id">${r.control_id}</span>${r.name}</td>
      <td>${r.category}</td>
      <td><span class="badge ${r.status}">${r.status.replace("-", " ")}</span></td>
      <td>View details &rarr;</td>
    `;
    tr.addEventListener("click", () => openModal(r));
    resultsBody.appendChild(tr);
  });
}

function openModal(r) {
  modalTitle.textContent = `${r.control_id} · ${r.name}`;
  modalStatus.textContent = r.status.toUpperCase();
  modalStatus.style.color =
    r.status === "compliant" ? "var(--accent)" : r.status === "partial" ? "var(--warn)" : "var(--danger)";
  modalEvidence.textContent = r.evidence || "No matching evidence found in document.";
  modalGap.textContent = r.gap_reason || "—";
  modalFix.textContent = r.fix_recommendation || "—";
  modalBackdrop.classList.remove("hidden");
}

modalClose.addEventListener("click", () => modalBackdrop.classList.add("hidden"));
modalBackdrop.addEventListener("click", (e) => {
  if (e.target === modalBackdrop) modalBackdrop.classList.add("hidden");
});

exportBtn.addEventListener("click", () => {
  window.open(`${API_BASE}/api/export-pdf`, "_blank");
});