const form = document.getElementById('generator-form');
const tokenInput = document.getElementById('token');
const domainInput = document.getElementById('domain');
const courseIdInput = document.getElementById('course-id');
const pdfInput = document.getElementById('pdf');
const dropzone = document.getElementById('dropzone');
const filePill = document.getElementById('file-pill');
const submitButton = document.getElementById('submit-btn');
const resetButton = document.getElementById('reset-btn');
const statusPanel = document.querySelector('.status-panel');
const statusLabel = document.getElementById('status-label');
const statusMessage = document.getElementById('status-message');
const progress = document.getElementById('progress');

const storageKeys = {
  token: 'demidec.canvas.token',
  domain: 'demidec.canvas.domain',
  courseId: 'demidec.canvas.courseId',
};

function setStatus(kind, label, message) {
  statusPanel.classList.remove('is-error', 'is-success');
  if (kind) {
    statusPanel.classList.add(kind);
  }
  statusLabel.textContent = label;
  statusMessage.textContent = message;
}

function setFileLabel(file) {
  filePill.textContent = file ? file.name : 'No file selected';
}

function loadSavedValues() {
  tokenInput.value = localStorage.getItem(storageKeys.token) || '';
  domainInput.value = localStorage.getItem(storageKeys.domain) || '';
  courseIdInput.value = localStorage.getItem(storageKeys.courseId) || '';
}

function saveValues() {
  localStorage.setItem(storageKeys.token, tokenInput.value.trim());
  localStorage.setItem(storageKeys.domain, domainInput.value.trim());
  localStorage.setItem(storageKeys.courseId, courseIdInput.value.trim());
}

function resetForm() {
  form.reset();
  pdfInput.value = '';
  setFileLabel(null);
  setStatus('', 'Ready', 'Pick a PDF and enter your Canvas settings to begin.');
  progress.hidden = true;
  statusPanel.classList.remove('is-error', 'is-success');
  localStorage.removeItem(storageKeys.token);
  localStorage.removeItem(storageKeys.domain);
  localStorage.removeItem(storageKeys.courseId);
}

function openFilePicker() {
  pdfInput.click();
}

loadSavedValues();
setFileLabel(pdfInput.files[0]);

[ tokenInput, domainInput, courseIdInput ].forEach((input) => {
  input.addEventListener('change', saveValues);
  input.addEventListener('blur', saveValues);
});

pdfInput.addEventListener('change', () => {
  setFileLabel(pdfInput.files[0]);
});

dropzone.addEventListener('click', openFilePicker);
dropzone.addEventListener('keydown', (event) => {
  if (event.key === 'Enter' || event.key === ' ') {
    event.preventDefault();
    openFilePicker();
  }
});

['dragenter', 'dragover'].forEach((eventName) => {
  dropzone.addEventListener(eventName, (event) => {
    event.preventDefault();
    event.stopPropagation();
    dropzone.classList.add('is-dragover');
  });
});

['dragleave', 'drop'].forEach((eventName) => {
  dropzone.addEventListener(eventName, (event) => {
    event.preventDefault();
    event.stopPropagation();
    dropzone.classList.remove('is-dragover');
  });
});

dropzone.addEventListener('drop', (event) => {
  const file = event.dataTransfer.files[0];
  if (!file) {
    return;
  }
  pdfInput.files = event.dataTransfer.files;
  setFileLabel(file);
});

resetButton.addEventListener('click', resetForm);

form.addEventListener('submit', async (event) => {
  event.preventDefault();

  if (!pdfInput.files[0]) {
    setStatus('is-error', 'Missing PDF', 'Choose a DemiDec PDF before generating quizzes.');
    return;
  }

  const formData = new FormData();
  formData.append('token', tokenInput.value.trim());
  formData.append('domain', domainInput.value.trim());
  formData.append('id', courseIdInput.value.trim());
  formData.append('file', pdfInput.files[0]);

  submitButton.disabled = true;
  resetButton.disabled = true;
  progress.hidden = false;
  setStatus('', 'Working', 'Uploading the PDF and generating quizzes in Canvas...');

  try {
    const response = await fetch('/convert', {
      method: 'POST',
      body: formData,
    });

    const responseText = await response.text();
    let payload = null;

    if (responseText) {
      try {
        payload = JSON.parse(responseText);
      } catch (parseError) {
        payload = null;
      }
    }

    if (!response.ok) {
      throw new Error((payload && payload.detail) || responseText || 'The import request failed.');
    }

    const successMessage =
      payload && typeof payload.created_quizzes === 'number' && typeof payload.created_questions === 'number'
        ? `Created ${payload.created_quizzes} quiz(es) and ${payload.created_questions} question(s) in Canvas.`
        : 'The request was sent to the Python backend successfully.';

    setStatus('is-success', 'Done', successMessage);
  } catch (error) {
    setStatus('is-error', 'Import failed', error.message || 'Something went wrong while creating quizzes.');
  } finally {
    submitButton.disabled = false;
    resetButton.disabled = false;
    progress.hidden = true;
    saveValues();
  }
});
