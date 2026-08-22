// Resume Analyzer - Frontend Logic
// Created by Saksham

const resumeInput = document.getElementById("resumeInput");
const fileName = document.getElementById("fileName");
const uploadBtn = document.getElementById("uploadBtn");
const analyzeBtn = document.getElementById("analyzeBtn");
const statusMsg = document.getElementById("statusMsg");
const loader = document.getElementById("loader");
const results = document.getElementById("results");

const scoreCircle = document.getElementById("scoreCircle");
const scoreValue = document.getElementById("scoreValue");
const goodList = document.getElementById("goodList");
const missingList = document.getElementById("missingList");
const suggestionsList = document.getElementById("suggestionsList");

let uploadedFilename = null;

resumeInput.addEventListener("change", () => {
  if (resumeInput.files.length > 0) {
    fileName.textContent = resumeInput.files[0].name;
  } else {
    fileName.textContent = "No file chosen";
  }
  // reset state when a new file is picked
  analyzeBtn.disabled = true;
  uploadedFilename = null;
  results.classList.add("hidden");
  setStatus("", "");
});

function setStatus(msg, type) {
  statusMsg.textContent = msg;
  statusMsg.className = "status-msg" + (type ? " " + type : "");
}

uploadBtn.addEventListener("click", async () => {
  if (!resumeInput.files.length) {
    setStatus("Please choose a PDF file first.", "error");
    return;
  }

  const file = resumeInput.files[0];
  if (!file.name.toLowerCase().endsWith(".pdf")) {
    setStatus("Only PDF files are allowed.", "error");
    return;
  }

  const formData = new FormData();
  formData.append("resume", file);

  setStatus("Uploading...", "");
  uploadBtn.disabled = true;

  try {
    const res = await fetch("/upload", {
      method: "POST",
      body: formData,
    });
    const data = await res.json();

    if (!res.ok) {
      setStatus(data.error || "Upload failed.", "error");
      uploadBtn.disabled = false;
      return;
    }

    uploadedFilename = data.filename;
    setStatus("File uploaded successfully. Click Analyze to continue.", "success");
    analyzeBtn.disabled = false;
  } catch (err) {
    setStatus("Could not connect to the server. Is app.py running?", "error");
  } finally {
    uploadBtn.disabled = false;
  }
});

analyzeBtn.addEventListener("click", async () => {
  if (!uploadedFilename) {
    setStatus("Please upload a PDF first.", "error");
    return;
  }

  results.classList.add("hidden");
  loader.classList.remove("hidden");
  analyzeBtn.disabled = true;
  uploadBtn.disabled = true;
  setStatus("", "");

  try {
    const res = await fetch("/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename: uploadedFilename }),
    });
    const data = await res.json();

    loader.classList.add("hidden");

    if (!res.ok) {
      setStatus(data.error || "Analysis failed.", "error");
      analyzeBtn.disabled = false;
      uploadBtn.disabled = false;
      return;
    }

    renderResults(data);
  } catch (err) {
    loader.classList.add("hidden");
    setStatus("Could not connect to the server. Is app.py running?", "error");
  } finally {
    analyzeBtn.disabled = false;
    uploadBtn.disabled = false;
  }
});

function renderResults(data) {
  results.classList.remove("hidden");

  const score = data.score;
  const percent = (score / 10) * 100;
  const degrees = (percent / 100) * 360;

  let color = "#c0392b"; // red for low
  if (score >= 7) color = "#1e8e5a"; // green for good
  else if (score >= 4) color = "#b7791f"; // orange for mid

  scoreCircle.style.background = `conic-gradient(${color} ${degrees}deg, #e1e6ec 0deg)`;
  scoreValue.textContent = score;
  scoreValue.style.color = color;

  fillList(goodList, data.found_good, "Nothing detected yet.");
  fillList(missingList, data.missing, "Nothing critical missing. Great job!");
  fillList(suggestionsList, data.suggestions, "No extra suggestions.");

  results.scrollIntoView({ behavior: "smooth", block: "start" });
}

function fillList(listEl, items, emptyText) {
  listEl.innerHTML = "";
  if (!items || items.length === 0) {
    const li = document.createElement("li");
    li.textContent = emptyText;
    li.classList.add("empty-note");
    li.style.setProperty("list-style", "none");
    listEl.appendChild(li);
    return;
  }
  items.forEach((item) => {
    const li = document.createElement("li");
    li.textContent = item;
    listEl.appendChild(li);
  });
}
