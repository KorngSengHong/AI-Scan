const input = document.getElementById("images");
const fileName = document.getElementById("file-name");
const previewContainer = document.getElementById("preview-container");
const form = document.getElementById("scan-form");
const submitButton = document.getElementById("submit-button");
const cameraPreview = document.getElementById("camera-preview");
const cameraPlaceholder = document.getElementById("camera-placeholder");
const captureCanvas = document.getElementById("capture-canvas");
const cameraStatus = document.getElementById("camera-status");
const startCameraButton = document.getElementById("start-camera");
const capturePhotoButton = document.getElementById("capture-photo");
const stopCameraButton = document.getElementById("stop-camera");
const clearPhotosButton = document.getElementById("clear-photos");
const MAX_PHOTOS = 10;
const MAX_TOTAL_BYTES = 7 * 1024 * 1024;
let previewUrls = [];
let cameraStream = null;
let capturedPhotos = [];

function updateCapturedPhotos() {
  const transfer = new DataTransfer();
  capturedPhotos.forEach((photo) => transfer.items.add(photo));
  input.files = transfer.files;

  previewUrls.forEach((url) => URL.revokeObjectURL(url));
  previewUrls = [];
  previewContainer.replaceChildren();
  capturedPhotos.forEach((photo, index) => {
    const url = URL.createObjectURL(photo);
    previewUrls.push(url);
    const figure = document.createElement("figure");
    const image = document.createElement("img");
    const caption = document.createElement("figcaption");
    const removeButton = document.createElement("button");
    image.src = url;
    image.alt = `Captured photo ${index + 1}`;
    caption.textContent = `Photo ${index + 1}`;
    removeButton.type = "button";
    removeButton.textContent = "Remove";
    removeButton.addEventListener("click", () => {
      capturedPhotos.splice(index, 1);
      updateCapturedPhotos();
    });
    caption.append(document.createElement("br"), removeButton);
    figure.append(image, caption);
    previewContainer.append(figure);
  });

  const count = capturedPhotos.length;
  fileName.textContent = count
    ? `${count} photo${count === 1 ? "" : "s"} captured`
    : "No photos captured";
  previewContainer.classList.toggle("hidden", count === 0);
  clearPhotosButton.hidden = count === 0;
  submitButton.disabled = count === 0;
  capturePhotoButton.disabled = !cameraStream || count >= MAX_PHOTOS;
}

async function startCamera() {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    cameraStatus.textContent = "Camera access is not available in this browser.";
    return;
  }
  if (typeof DataTransfer === "undefined") {
    cameraStatus.textContent = "This browser cannot prepare captured photos for scanning.";
    return;
  }

  startCameraButton.disabled = true;
  try {
    cameraStream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: "environment" } },
      audio: false
    });
    cameraPreview.srcObject = cameraStream;
    cameraPreview.classList.remove("hidden");
    cameraPlaceholder.classList.add("hidden");
    await cameraPreview.play();
    cameraStatus.textContent = "Camera ready. Capture up to 10 photos, then scan them.";
    startCameraButton.disabled = true;
    stopCameraButton.disabled = false;
    updateCapturedPhotos();
  } catch (error) {
    stopCamera();
    cameraStatus.textContent = error.name === "NotAllowedError"
      ? "Camera permission was denied. Allow camera access in your browser and try again."
      : `Could not start the camera: ${error.message}`;
  }
}

function stopCamera() {
  if (cameraStream) {
    cameraStream.getTracks().forEach((track) => track.stop());
    cameraStream = null;
  }
  cameraPreview.srcObject = null;
  cameraPreview.classList.add("hidden");
  cameraPlaceholder.classList.remove("hidden");
  startCameraButton.disabled = false;
  capturePhotoButton.disabled = true;
  stopCameraButton.disabled = true;
}

function capturePhoto() {
  if (!cameraStream || !cameraPreview.videoWidth) {
    cameraStatus.textContent = "Wait for the camera preview before capturing.";
    return;
  }
  if (capturedPhotos.length >= MAX_PHOTOS) {
    cameraStatus.textContent = `You can capture up to ${MAX_PHOTOS} photos per scan.`;
    return;
  }

  const scale = Math.min(1, 1280 / cameraPreview.videoWidth, 1280 / cameraPreview.videoHeight);
  captureCanvas.width = Math.round(cameraPreview.videoWidth * scale);
  captureCanvas.height = Math.round(cameraPreview.videoHeight * scale);
  const context = captureCanvas.getContext("2d");
  if (!context) {
    cameraStatus.textContent = "Could not prepare this photo. Please try again.";
    return;
  }
  context.drawImage(
    cameraPreview,
    0,
    0,
    captureCanvas.width,
    captureCanvas.height
  );
  captureCanvas.toBlob((blob) => {
    if (!blob) {
      cameraStatus.textContent = "Could not capture this photo. Please try again.";
      return;
    }

    const currentBytes = capturedPhotos.reduce((total, photo) => total + photo.size, 0);
    if (currentBytes + blob.size > MAX_TOTAL_BYTES) {
      cameraStatus.textContent = "The photos are too large for the 8 MB scan limit. Remove a photo and try again.";
      return;
    }

    const photo = new File(
      [blob],
      `camera-${Date.now()}-${capturedPhotos.length + 1}.jpg`,
      { type: "image/jpeg" }
    );
    capturedPhotos.push(photo);
    updateCapturedPhotos();
    cameraStatus.textContent = `Captured ${capturedPhotos.length} of ${MAX_PHOTOS} photos.`;
  }, "image/jpeg", 0.85);
}

startCameraButton.addEventListener("click", startCamera);
capturePhotoButton.addEventListener("click", capturePhoto);
stopCameraButton.addEventListener("click", stopCamera);
clearPhotosButton.addEventListener("click", () => {
  capturedPhotos = [];
  updateCapturedPhotos();
});

form.addEventListener("submit", (event) => {
  if (!capturedPhotos.length) {
    event.preventDefault();
    cameraStatus.textContent = "Capture at least one photo before scanning.";
    return;
  }
  stopCamera();
  submitButton.disabled = true;
  submitButton.textContent = "Scanning photos…";
});

window.addEventListener("pagehide", stopCamera);
