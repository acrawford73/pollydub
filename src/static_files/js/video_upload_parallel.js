// video_upload_parallel.js
(function () {
  const CREATE_UPLOAD_URL = "/upload/create/";
  const GENERATE_PART_URL = "/upload/part/";
  const COMPLETE_UPLOAD_URL = "/upload/complete/";
  const CANCEL_UPLOAD_URL = "/upload/cancel/";
  const CHUNK_SIZE = 10 * 1024 * 1024;
  const MAX_RETRIES = 3;
  const MAX_CONCURRENCY = 4; // parallel uploads
  const LOCALSTORAGE_PREFIX = "upload:";

  function getCSRFToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    if (meta && meta.content) {
      return meta.content;
    }
    const input = document.querySelector('[name=csrfmiddlewaretoken]');
    if (input && input.value) {
      return input.value;
    }
    const name = "csrftoken";
    const match = document.cookie.match(new RegExp('(^|; )' + name + '=([^;]+)'));
    return match ? decodeURIComponent(match[2]) : "";
  }

  function nowIso() { return new Date().toISOString(); }

  const fileInput = document.getElementById("fileInput");
  const titleInput = document.getElementById("title");
  const origLangSelect = document.getElementById("original_language");
  const langCheckboxes = document.querySelectorAll("input[name='languages[]']");
  const startBtn = document.getElementById("startUploadBtn");
  const pauseBtn = document.getElementById("pauseBtn");
  const resumeBtn = document.getElementById("resumeBtn");
  const cancelBtn = document.getElementById("cancelBtn");
  const progressBar = document.getElementById("progressBar");
  const progressText = document.getElementById("progressText");

  let controller = {
    paused: false,
    cancelled: false,
    abortControllers: {}
  };

  function getSelectedLanguages() {
    return Array.from(langCheckboxes).filter(cb => cb.checked).map(cb => cb.value);
  }

  function loadState(sessionKey) {
    try { return JSON.parse(localStorage.getItem(LOCALSTORAGE_PREFIX + sessionKey)); }
    catch (e) { return null; }
  }
  function saveState(sessionKey, state) {
    state.updatedAt = nowIso();
    localStorage.setItem(LOCALSTORAGE_PREFIX + sessionKey, JSON.stringify(state));
  }
  function clearState(sessionKey) { localStorage.removeItem(LOCALSTORAGE_PREFIX + sessionKey); }

  function computeProgress(state) {
    const uploaded = Object.keys(state.uploadedParts).length;
    const total = state.numParts || 1;
    return Math.round((uploaded / total) * 100);
  }

  async function startUpload() {
    controller.paused = false;
    controller.cancelled = false;

    const file = fileInput.files[0];
    if (!file) { alert("Select a file first"); return; }
    const fileSize = file.size;
    const fileType = file.type || "application/octet-stream";
    const fileName = `${Date.now()}_${file.name}`;
    const title = titleInput.value || file.name;
    const origLang = origLangSelect.value;
    const selectedLanguages = getSelectedLanguages();
    const sessionKey = `${fileName}:${fileSize}`;

    let state = loadState(sessionKey);
    if (!state) {
      const payload = { file_name: fileName, file_type: fileType, file_size: fileSize, title, original_language: origLang, languages: selectedLanguages };
      const createResp = await fetch(CREATE_UPLOAD_URL, { method: "POST", headers: { "Content-Type": "application/json", "X-CSRFToken": getCSRFToken() }, body: JSON.stringify(payload), credentials: "same-origin" });
      const createData = await createResp.json();
      state = {
        sessionKey, uploadId: createData.upload_id, sessionId: createData.session_id || null,
        fileName, fileSize, fileType, title, origLang, selectedLanguages,
        partSize: CHUNK_SIZE, numParts: Math.ceil(fileSize / CHUNK_SIZE), uploadedParts: {}, createdAt: nowIso(), updatedAt: nowIso()
      };
      saveState(sessionKey, state);
    }

    progressBar.value = computeProgress(state);
    progressText.innerText = `${progressBar.value}%`;
    if (pauseBtn) pauseBtn.disabled = false;

    try { await uploadParallel(file, state); await finalizeUpload(state); clearState(sessionKey); progressBar.value = 100; progressText.innerText = "100% - Complete"; alert("Upload complete"); }
    catch (err) { console.error("Upload failed", err); progressText.innerText = "Upload failed"; alert("Upload failed: " + err.message); }
  }

  async function uploadParallel(file, state) {
    const totalParts = state.numParts;
    const queue = [];
    for (let i = 1; i <= totalParts; i++) if (!state.uploadedParts[i]) queue.push(i);

    async function worker() {
      while (queue.length > 0) {
        if (controller.cancelled) throw new Error("Cancelled");
        while (controller.paused) await new Promise(r => setTimeout(r, 300));
        const partNumber = queue.shift();
        const start = (partNumber - 1) * state.partSize;
        const end = Math.min(start + state.partSize, state.fileSize);
        const blob = file.slice(start, end);
        const etag = await uploadPartWithRetry(state, partNumber, blob);
        state.uploadedParts[partNumber] = etag;
        saveState(state.sessionKey, state);
        progressBar.value = computeProgress(state);
        progressText.innerText = `${progressBar.value}% (part ${partNumber}/${totalParts})`;
      }
    }

    const workers = Array.from({ length: Math.min(MAX_CONCURRENCY, queue.length) }, () => worker());
    await Promise.all(workers);
  }

  async function uploadPartWithRetry(state, partNumber, blob) {
    let attempt = 0;
    while (attempt < MAX_RETRIES) {
      attempt += 1;
      try { return await uploadPart(state, partNumber, blob); }
      catch (err) { if (attempt >= MAX_RETRIES) throw err; await new Promise(r => setTimeout(r, 500 * Math.pow(2, attempt))); }
    }
  }

  async function uploadPart(state, partNumber, blob) {
    const genResp = await fetch(GENERATE_PART_URL, { method: "POST", headers: { "Content-Type": "application/json", "X-CSRFToken": getCSRFToken() }, body: JSON.stringify({ upload_id: state.uploadId, file_name: state.fileName, part_number: partNumber }), credentials: "same-origin" });
    const { url } = await genResp.json();
    const ac = new AbortController();
    controller.abortControllers[partNumber] = ac;
    const putResp = await fetch(url, { method: "PUT", body: blob, signal: ac.signal });
    delete controller.abortControllers[partNumber];
    if (!putResp.ok) throw new Error("Part upload failed");
    return putResp.headers.get("ETag");
  }

  async function finalizeUpload(state) {
    const parts = Object.keys(state.uploadedParts).map(n => ({ PartNumber: parseInt(n, 10), ETag: state.uploadedParts[n] })).sort((a,b) => a.PartNumber - b.PartNumber);
    const payload = { upload_id: state.uploadId, file_name: state.fileName, parts, languages: state.selectedLanguages, title: state.title };
    const completeResp = await fetch(COMPLETE_UPLOAD_URL, { method: "POST", headers: { "Content-Type": "application/json", "X-CSRFToken": getCSRFToken() }, body: JSON.stringify(payload), credentials: "same-origin" });
    if (!completeResp.ok) throw new Error("Failed to finalize upload");
    return completeResp.json();
  }

  async function cancelUpload(state) {
    controller.cancelled = true;
    Object.values(controller.abortControllers).forEach(ac => ac.abort());
    controller.abortControllers = {};
    await fetch(CANCEL_UPLOAD_URL, { method: "POST", headers: { "Content-Type": "application/json", "X-CSRFToken": getCSRFToken() }, body: JSON.stringify({ upload_id: state.uploadId, file_name: state.fileName }), credentials: "same-origin" });
    clearState(state.sessionKey);
    progressText.innerText = "Cancelled";
    progressBar.value = 0;
  }

  if (startBtn) startBtn.addEventListener("click", startUpload);
  if (pauseBtn) pauseBtn.addEventListener("click", () => { controller.paused = true; pauseBtn.disabled = true; resumeBtn.disabled = false; progressText.innerText = "Paused"; });
  if (resumeBtn) resumeBtn.addEventListener("click", () => { controller.paused = false; pauseBtn.disabled = false; resumeBtn.disabled = true; progressText.innerText = "Resuming"; });
  if (cancelBtn) cancelBtn.addEventListener("click", async () => {
    const file = fileInput.files[0]; if (!file) { alert("No active file to cancel"); return; }
    let state = null;
    for (let i = 0; i < localStorage.length; i++) { const key = localStorage.key(i); if (key.startsWith(LOCALSTORAGE_PREFIX)) { const st = JSON.parse(localStorage.getItem(key)); if (st && st.fileSize === file.size && st.fileName.endsWith(file.name)) { state = st; break; } } }
    if (!state) { alert("No upload session found"); return; }
    if (confirm("Cancel upload and remove uploaded parts?")) await cancel

Upload(state);  
});

})();