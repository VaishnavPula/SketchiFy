"use strict";

const $ = (selector) => document.querySelector(selector);
const promptInput = $("#prompt");
const charCount = $("#charCount");
const form = $("#generateForm");
const generateBtn = $("#generateBtn");
const emptyState = $("#emptyState");
const loadingState = $("#loadingState");
const generatedImage = $("#generatedImage");
const resultActions = $("#resultActions");
const downloadBtn = $("#downloadBtn");
const galleryGrid = $("#galleryGrid");
const toast = $("#toast");
let lastRequest = null;
let toastTimer;

function notify(message) {
  toast.textContent = message;
  toast.classList.add("visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("visible"), 3200);
}

function setLoading(isLoading) {
  generateBtn.disabled = isLoading;
  generateBtn.innerHTML = isLoading
    ? '<span class="button-spinner"></span> Generating...'
    : '<span>✦</span> Create my image <span class="button-arrow">↗</span>';
  loadingState.hidden = !isLoading;
  if (isLoading) {
    emptyState.hidden = true;
    generatedImage.hidden = true;
    resultActions.hidden = true;
  }
}

function showImage(item) {
  return new Promise((resolve, reject) => {
    generatedImage.onload = () => {
      generatedImage.hidden = false;
      emptyState.hidden = true;
      loadingState.hidden = true;
      resultActions.hidden = false;
      downloadBtn.href = item.image;
      downloadBtn.download = `sketchify-${item.id}.png`;
      $("#resultDescription").textContent = `${item.width} × ${item.height} · ${item.style === "none" ? "Original prompt" : item.style}`;
      resolve();
    };
    generatedImage.onerror = () => reject(new Error("The image was generated but could not be displayed."));
    generatedImage.src = `${item.image}?v=${Date.now()}`;
  });
}

promptInput.addEventListener("input", () => {
  charCount.textContent = `${promptInput.value.length} / 2000`;
});

document.querySelectorAll(".prompt-chip").forEach((button) => {
  button.addEventListener("click", () => {
    promptInput.value = button.dataset.prompt;
    promptInput.dispatchEvent(new Event("input", { bubbles: true }));
    promptInput.focus();
  });
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const prompt = promptInput.value.trim();
  if (!prompt) return notify("Please enter an image description.");
  if (prompt.length > 2000) return notify("Your prompt is too long.");

  lastRequest = {
    prompt,
    imageSize: $("#imageSize").value,
    style: $("#style").value,
    seed: $("#seed").value.trim() || null,
  };
  setLoading(true);
  $("#result").scrollIntoView({ behavior: "smooth", block: "start" });

  try {
    const response = await fetch("/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(lastRequest),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || `Request failed (${response.status}).`);
    await showImage(data);
    await loadGallery();
    notify("Your image has been created and saved.");
  } catch (error) {
    emptyState.hidden = false;
    emptyState.querySelector("h3").textContent = "Generation unsuccessful";
    emptyState.querySelector("p").textContent = error.message;
    notify(error.message);
  } finally {
    setLoading(false);
  }
});

$("#newProjectBtn").addEventListener("click", () => {
  form.reset();
  charCount.textContent = "0 / 2000";
  generatedImage.hidden = true;
  generatedImage.removeAttribute("src");
  resultActions.hidden = true;
  loadingState.hidden = true;
  emptyState.hidden = false;
  emptyState.querySelector("h3").textContent = "Your next masterpiece starts here.";
  emptyState.querySelector("p").textContent = "Enter a prompt above and generate your first image.";
  $("#resultDescription").textContent = "Your generated image will appear here.";
  promptInput.focus();
  $("#studio").scrollIntoView({ behavior: "smooth" });
});

$("#regenerateBtn").addEventListener("click", () => {
  if (!lastRequest) return notify("Generate an image first.");
  promptInput.value = lastRequest.prompt;
  $("#imageSize").value = lastRequest.imageSize;
  $("#style").value = lastRequest.style;
  $("#seed").value = lastRequest.seed || "";
  form.requestSubmit();
});

function makeGalleryCard(item) {
  const card = document.createElement("article");
  card.className = "gallery-item";
  card.dataset.favorite = String(item.favorite);

  const imageLink = document.createElement("button");
  imageLink.type = "button";
  imageLink.className = "gallery-image-button";
  imageLink.setAttribute("aria-label", "Preview this creation");
  const image = document.createElement("img");
  image.src = item.image;
  image.alt = item.prompt;
  image.loading = "lazy";
  imageLink.append(image);
  imageLink.addEventListener("click", async () => {
    try { await showImage(item); $("#result").scrollIntoView({ behavior: "smooth" }); }
    catch (error) { notify(error.message); }
  });

  const details = document.createElement("div");
  details.className = "gallery-details";
  const description = document.createElement("p");
  description.className = "gallery-prompt";
  description.textContent = item.prompt;
  const meta = document.createElement("span");
  meta.className = "gallery-meta";
  meta.textContent = `${item.width} × ${item.height} · ${new Date(item.createdAt).toLocaleString()}`;
  const actions = document.createElement("div");
  actions.className = "gallery-actions";

  const favorite = document.createElement("button");
  favorite.type = "button";
  favorite.className = "icon-btn";
  favorite.textContent = item.favorite ? "♥ Saved" : "♡ Favorite";
  favorite.setAttribute("aria-label", "Toggle favorite");
  favorite.addEventListener("click", async () => {
    try {
      const res = await fetch(`/api/creations/${encodeURIComponent(item.id)}/favorite`, { method: "PATCH" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Could not update favorite.");
      await loadGallery();
    } catch (error) { notify(error.message); }
  });

  const download = document.createElement("a");
  download.className = "icon-btn";
  download.href = item.image;
  download.download = `sketchify-${item.id}.png`;
  download.textContent = "↓ Download";

  const remove = document.createElement("button");
  remove.type = "button";
  remove.className = "icon-btn danger-btn";
  remove.textContent = "Delete";
  remove.addEventListener("click", async () => {
    if (!window.confirm("Delete this creation permanently?")) return;
    try {
      const res = await fetch(`/api/creations/${encodeURIComponent(item.id)}`, { method: "DELETE" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Could not delete image.");
      if (downloadBtn.href.endsWith(item.image)) {
        generatedImage.hidden = true;
        resultActions.hidden = true;
        emptyState.hidden = false;
      }
      await loadGallery();
      notify("Creation deleted.");
    } catch (error) { notify(error.message); }
  });

  actions.append(favorite, download, remove);
  details.append(description, meta, actions);
  card.append(imageLink, details);
  return card;
}

async function loadGallery() {
  const response = await fetch("/api/history");
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Could not load gallery.");
  const filter = $("#galleryFilter").value;
  const items = filter === "favorites" ? data.creations.filter((item) => item.favorite) : data.creations;
  galleryGrid.replaceChildren();
  $("#galleryCount").textContent = `${data.creations.length} image${data.creations.length === 1 ? "" : "s"}`;
  if (!items.length) {
    const empty = document.createElement("div");
    empty.className = "gallery-empty";
    empty.textContent = filter === "favorites" ? "No favorites yet. Save an image using the Favorite button." : "Your gallery is waiting for its first creation.";
    galleryGrid.append(empty);
    return;
  }
  items.forEach((item) => galleryGrid.append(makeGalleryCard(item)));
}

$("#galleryFilter").addEventListener("change", () => loadGallery().catch((e) => notify(e.message)));
$("#refreshGalleryBtn").addEventListener("click", () => loadGallery().catch((e) => notify(e.message)));

async function loadStatus() {
  try {
    const response = await fetch("/api/status");
    const status = await response.json();
    $("#deviceLabel").textContent = status.device === "cuda" ? "GPU acceleration active" : "CPU inference mode";
    $("#deviceDescription").textContent = status.deviceName;
  } catch { /* Status card is informative; generation remains available. */ }
}

loadGallery().catch((error) => notify(error.message));
loadStatus();
