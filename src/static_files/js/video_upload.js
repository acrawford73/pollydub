// video_upload.js
// Resumable multipart uploader for S3-compatible storage (DigitalOcean Spaces)
// Requires these endpoints in Django:
// - create upload:    POST -> CREATE_UPLOAD_URL
// - generate part:    POST -> GENERATE_PART_URL
// - complete upload:  POST -> COMPLETE_UPLOAD_URL
// - cancel upload:    POST -> CANCEL_UPLOAD_URL
//
// Expected JSON shapes are compatible with the server code provided earlier.

(function () {
  // Config - adjust as needed
  const CREATE_UPLOAD_URL = "/upload/create/";      // must accept JSON {file_name, file_type, file_size, title, original_language, languages}
  const GENERATE_PART_URL = "/upload/part/";        // must accept JSON {upload_id, file_name, part_number}
  const COMPLETE_UPLOAD_URL = "/upload/complete/";  // must accept JSON {upload_id, file_name, parts, languages, title}
  const CANCEL_UPLOAD_URL = "/upload/cancel/";      // must accept JSON {upload_id, file_name}
  const CHUNK_SIZE = 10 * 1024 * 1024; // 10 MB chunk size - tune to your users
  const MAX_RETRIES = 3;
  const MAX_CONCURRENCY = 1; // sequential by default; increase for parallel uploads
  const LOCALSTORAGE_PREFIX = "upload:"; // prefix for persisted upload state

  // Utilities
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

  function nowIso() {
    return new Date().toISOString();
  }

  // Persistent upload state structure saved to localStorage:
  // {
  //   sessionKey, uploadId, fileName, fileSize, fileType, title, origLang,
  //   selectedLanguages: [...],
  //   partSize, numParts,
  //   uploadedParts: { partNumber: ETag, ... },
  //   createdAt, updatedAt, sessionId (optional)
  // }
  function loadState(sessionKey) {
    try {
      const raw = localStorage.getItem(LOCALSTORAGE_PREFIX + sessionKey);
      return raw ? JSON.parse(raw) : null;
    } catch (e) {
      console.error("Failed to parse saved upload state", e);
      return null;
    }
  }
  function saveState(sessionKey, state) {
    state.updatedAt = nowIso();
    localStorage.setItem(LOCALSTORAGE_PREFIX + sessionKey, JSON.stringify(state));
  }
  function clearState(sessionKey) {
    localStorage.removeItem(LOCALSTORAGE_PREFIX + sessionKey);
  }

  // DOM bindings
  const fileInput = document.getElementById("fileInput");
  const titleInput = document.querySelector("input[name='title']");
  const origLangSelect = document.querySelector("select[name='original_language']");
  const langCheckboxes = document.querySelectorAll("input[name='languages[]']");
  const startBtn = document.getElementById("startUploadBtn");
  const pauseBtn = document.getElementById("pauseBtn");
  const resumeBtn = document.getElementById("resumeBtn");
  const cancelBtn = document.getElementById("cancelBtn");
  const progressBar = document.getElementById("progressBar");
  const progressText = document.getElementById("progressText");

  // Internal state
  let controller = {
    paused: false,
    cancelled: false,
    abortControllers: {}, // partNumber -> AbortController
  };

  // Helper to collect selected languages
  function getSelectedLanguages() {
    return Array.from(langCheckboxes).filter(cb => cb.checked).map(cb => cb.value);
  }

  // Initialize UI state
  if (pauseBtn) pauseBtn.disabled = true;
  if (resumeBtn) resumeBtn.disabled = true;

  // Main flow
  async function startUpload() {
    controller.paused = false;
    controller.cancelled = false;

    const file = fileInput.files[0];
    if (!file) {
      alert("Select a file first");
      return;
    }
    const fileSize = file.size;
    const fileType = file.type || "application/octet-stream";
    const fileName = `${Date.now()}_${file.name}`; // prefix to avoid collisions
    const title = titleInput ? titleInput.value || file.name : file.name;
    const origLang = origLangSelect ? origLangSelect.value : null;
    const selectedLanguages = getSelectedLanguages();

    const sessionKey = `${fileName}:${fileSize}`;

    // Check existing state (resume)
    let state = loadState(sessionKey);
    if (!state) {
      // Create upload session on server
      const payload = {
        file_name: fileName,
        file_type: fileType,
        file_size: fileSize,
        title,
        original_language: origLang,
        languages: selectedLanguages
      };

      const createResp = await fetch(CREATE_UPLOAD_URL, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCSRFToken()
        },
        body: JSON.stringify(payload),
        credentials: "same-origin"
      });
      if (!createResp.ok) {
        const text = await createResp.text();
        console.error("create upload failed", text);
        alert("Failed to initialize upload");
        return;
      }
      const createData = await createResp.json();
      state = {
        sessionKey,
        uploadId: createData.upload_id,
        sessionId: createData.session_id || null,
        fileName,
        fileSize,
        fileType,
        title,
        origLang,
        selectedLanguages,
        partSize: CHUNK_SIZE,
        numParts: Math.ceil(fileSize / CHUNK_SIZE),
        uploadedParts: {}, // map partNumber -> ETag
        createdAt: nowIso(),
        updatedAt: nowIso()
      };
      saveState(sessionKey, state);
      // increment metric server side if desired inside create endpoint
    } else {
      console.log("Resuming existing upload session", state.uploadId);
    }

    // UI
    progressBar.value = computeProgress(state);
    progressText.innerText = `${progressBar.value}%`;
    if (pauseBtn) pauseBtn.disabled = false;

    try {
      await uploadLoop(file, state);
      if (!controller.cancelled) {
        await finalizeUpload(state);
        clearState(sessionKey);
        progressBar.value = 100;
        progressText.innerText = "100% - Complete";
        if (pauseBtn) pauseBtn.disabled = true;
        if (resumeBtn) resumeBtn.disabled = true;
        alert("Upload complete");
      } else {
        // cancelled - already aborted on server by cancel handler
        progressText.innerText = "Cancelled";
      }
    } catch (err) {
      console.error("Upload failed", err);
      progressText.innerText = "Upload failed";
      alert("Upload failed: " + (err && err.message ? err.message : "unknown"));
    }
  }

  function computeProgress(state) {
    const uploaded = Object.keys(state.uploadedParts).length;
    const total = state.numParts || 1;
    return Math.round((uploaded / total) * 100);
  }

  async function uploadLoop(file, state) {
    const totalParts = state.numParts;
    // Upload lowest-numbered missing part first
    for (let partNumber = 1; partNumber <= totalParts; partNumber++) {
      if (controller.cancelled) throw new Error("cancelled");
      while (controller.paused) {
        await new Promise(resolve => setTimeout(resolve, 300));
        if (controller.cancelled) throw new Error("cancelled");
      }
      // skip if already uploaded
      if (state.uploadedParts[String(partNumber)]) continue;
      const start = (partNumber - 1) * state.partSize;
      const end = Math.min(start + state.partSize, state.fileSize);
      const blob = file.slice(start, end);
      const etag = await uploadPartWithRetry(state, partNumber, blob);
      state.uploadedParts[String(partNumber)] = etag;
      saveState(state.sessionKey, state);
      progressBar.value = computeProgress(state);
      progressText.innerText = `${progressBar.value}% (part ${partNumber}/${totalParts})`;
    }
  }

  async function uploadPartWithRetry(state, partNumber, blob) {
    let attempt = 0;
    while (attempt < MAX_RETRIES) {
      attempt += 1;
      try {
        return await uploadPart(state, partNumber, blob);
      } catch (err) {
        console.warn(`Part ${partNumber} attempt ${attempt} failed:`, err);
        if (attempt >= MAX_RETRIES) throw err;
        // exponential backoff
        await new Promise(r => setTimeout(r, 500 * Math.pow(2, attempt)));
      }
    }
  }

  async function uploadPart(state, partNumber, blob) {
    // Ask server for presigned URL for this part
    const genResp = await fetch(GENERATE_PART_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCSRFToken()
      },
      body: JSON.stringify({
        upload_id: state.uploadId,
        file_name: state.fileName,
        part_number: partNumber
      }),
      credentials: "same-origin"
    });
    if (!genResp.ok) {
      const text = await genResp.text();
      throw new Error("Failed to get presigned URL: " + text);
    }
    const { url } = await genResp.json();

    // Upload using fetch PUT to presigned URL.
    // Use AbortController so we could optionally cancel mid-request.
    const ac = new AbortController();
    controller.abortControllers[partNumber] = ac;
    const putResp = await fetch(url, { method: "PUT", body: blob, signal: ac.signal });

    // cleanup controller
    delete controller.abortControllers[partNumber];

    if (!putResp.ok) {
      const text = await putResp.text();
      throw new Error("Part upload failed: " + text);
    }

    // S3/Spaces returns ETag header; store it for complete call
    const etag = putResp.headers.get("ETag") || putResp.headers.get("etag");
    if (!etag) {
      // Some S3-compatible endpoints return quotes around ETag. Accept whatever present.
      console.warn("No ETag returned for part", partNumber);
    }
    return etag;
  }

  async function finalizeUpload(state) {
    // Build parts list in the format expected by complete_multipart_upload:
    // [ { PartNumber: 1, ETag: "..." }, ... ]
    const parts = Object.keys(state.uploadedParts)
      .map(n => ({ PartNumber: parseInt(n, 10), ETag: state.uploadedParts[n] }))
      .sort((a, b) => a.PartNumber - b.PartNumber);

    const payload = {
      upload_id: state.uploadId,
      file_name: state.fileName,
      parts,
      languages: state.selectedLanguages,
      title: state.title,
    };

    const completeResp = await fetch(COMPLETE_UPLOAD_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCSRFToken()
      },
      body: JSON.stringify(payload),
      credentials: "same-origin"
    });

    if (!completeResp.ok) {
      const text = await completeResp.text();
      throw new Error("Failed to finalize upload: " + text);
    }
    const result = await completeResp.json();
    return result;
  }

  async function cancelUpload(state) {
    // stop further uploads locally
    controller.cancelled = true;

    // abort any active fetch PUTs
    for (const key in controller.abortControllers) {
      try {
        controller.abortControllers[key].abort();
      } catch (e) {
        console.warn("Failed to abort controller for part", key, e);
      }
    }
    controller.abortControllers = {};

    // call server cancel endpoint to abort multipart upload
    try {
      const cancelResp = await fetch(CANCEL_UPLOAD_URL, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCSRFToken()
        },
        body: JSON.stringify({ upload_id: state.uploadId, file_name: state.fileName }),
        credentials: "same-origin"
      });
      if (!cancelResp.ok) {
        console.warn("Server cancel returned non-OK", await cancelResp.text());
      } else {
        const json = await cancelResp.json();
        console.log("Cancel response", json);
      }
    } catch (e) {
      console.error("Failed to call cancel endpoint", e);
    } finally {
      // clear persisted state
      clearState(state.sessionKey);
      progressText.innerText = "Cancelled";
      progressBar.value = 0;
    }
  }

  // Public event handlers wired to DOM
  if (startBtn) startBtn.addEventListener("click", async (ev) => {
    ev.preventDefault();
    await startUpload();
  });

  if (pauseBtn) pauseBtn.addEventListener("click", (ev) => {
    ev.preventDefault();
    controller.paused = true;
    if (pauseBtn) { pauseBtn.disabled = true; }
    if (resumeBtn) { resumeBtn.disabled = false; }
    progressText.innerText = "Paused";
  });

  if (resumeBtn) resumeBtn.addEventListener("click", (ev) => {
    ev.preventDefault();
    controller.paused = false;
    if (pauseBtn) { pauseBtn.disabled = false; }
    if (resumeBtn) { resumeBtn.disabled = true; }
    progressText.innerText = "Resuming";
  });

  if (cancelBtn) cancelBtn.addEventListener("click", async (ev) => {
    ev.preventDefault();
    // find the active upload state in localStorage, or create from current inputs
    const file = fileInput.files[0];
    if (!file) {
      alert("No active file to cancel");
      return;
    }
    const fileName = `${Date.now()}_${file.name}`; // this might not match an existing sessionKey if not saved; better to read visible session
    // Try to find any matching state by file size and filename prefix
    let foundState = null;
    // simple heuristic: search localStorage keys
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      if (!key || !key.startsWith(LOCALSTORAGE_PREFIX)) continue;
      try {
        const st = JSON.parse(localStorage.getItem(key));
        if (st && st.fileSize === file.size && st.fileName && st.fileName.endsWith(file.name)) {
          foundState = st;
          break;
        }
      } catch (e) { /* ignore */ }
    }
    if (!foundState) {
      // fallback: build minimal cancel structure if user just started and no persisted state
      alert("No upload session found to cancel. If you just started uploading, reload the page and try cancel again.");
      return;
    }
    // confirm
    if (!confirm("Cancel upload and remove uploaded parts?")) return;
    await cancelUpload(foundState);
  });

  // On load: detect resumable sessions and attach resume UI if present
  window.addEventListener("load", () => {
    // quick scan of localStorage for any upload:* keys
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      if (!key || !key.startsWith(LOCALSTORAGE_PREFIX)) continue;
      try {
        const st = JSON.parse(localStorage.getItem(key));
        if (st && st.uploadId && !st.completed) {
          // show an offer to resume
          if (confirm(`Resume previous upload for ${st.fileName}?`)) {
            // restore form values if available
            // note: selecting file in <input type=file> cannot be set programmatically for security
            // but we can resume only if the same file is reselected by user. Inform them.
            alert("To resume, please re-select the same file in the file picker and click Start Upload.");
          }
        }
      } catch (e) { /* ignore invalid states */ }
    }
  });

})();