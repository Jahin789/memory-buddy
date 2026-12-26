'use strict';
// Family voice messages: record (or upload) a short message in the caregiver form,
// keep it with the person's profile, and play it to the patient.
// Loaded after app.js and uses its helpers ($, esc, speak).

const VOICE_MAX_SECONDS = 30;
const VOICE_MAX_FILE_BYTES = 700 * 1024; // browser storage is only about 5 MB in total

let voiceDraft = null;      // the message in the form right now (a data: URL), or null
let voiceRecorder = null;   // the active MediaRecorder, or null
let voiceStarting = false;  // waiting for the microphone permission
let voiceAsk = 0;           // goes up when a recording is cancelled, so late answers are ignored
let voicePlayer = null;     // the message playing right now, or null

function voiceStatus(text) { $('voiceStatus').textContent = text; }

function updateVoiceButtons() {
  const recording = Boolean(voiceRecorder);
  $('voiceRecord').hidden = recording;
  $('voiceRecord').disabled = voiceStarting;
  $('voiceRecord').textContent = voiceDraft ? '● Record again' : '● Record';
  $('voiceStop').hidden = !recording;
  $('voicePlay').hidden = recording || !voiceDraft;
  $('voiceRemove').hidden = recording || !voiceDraft;
}

// app.js calls this when the form is cleared (null) or a person is being edited.
function setVoiceDraft(voice) {
  cancelRecording();
  voiceDraft = voice || null;
  $('voiceFile').value = '';
  voiceStatus(voiceDraft ? 'This person has a voice message.' : '');
  updateVoiceButtons();
}

function toDataUrl(blob) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = () => reject(new Error('Could not read the recording.'));
    reader.readAsDataURL(blob);
  });
}

async function startRecording() {
  if (voiceRecorder || voiceStarting) return;
  if (!navigator.mediaDevices || !window.MediaRecorder) {
    voiceStatus('Recording is not available in this browser. You can upload an audio file instead.');
    return;
  }
  stopVoice();
  voiceStarting = true;
  updateVoiceButtons();
  const ask = ++voiceAsk;
  let mic;
  try {
    mic = await navigator.mediaDevices.getUserMedia({ audio: true });
  } catch {
    if (ask === voiceAsk) voiceStatus('Microphone unavailable. Allow it in the browser, or upload an audio file.');
    return;
  } finally {
    if (ask === voiceAsk) { voiceStarting = false; updateVoiceButtons(); }
  }
  if (ask !== voiceAsk) { mic.getTracks().forEach(t => t.stop()); return; }

  const recorder = new MediaRecorder(mic, { audioBitsPerSecond: 32000 });
  const chunks = [];
  let seconds = 0;
  const tick = () => voiceStatus('Recording… ' + seconds + ' of ' + VOICE_MAX_SECONDS + ' seconds');
  const timer = setInterval(() => {
    seconds++;
    tick();
    if (seconds >= VOICE_MAX_SECONDS) stopRecording();
  }, 1000);
  recorder.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
  recorder.onstop = async () => {
    clearInterval(timer);
    mic.getTracks().forEach(t => t.stop());
    if (voiceRecorder === recorder) voiceRecorder = null;
    if (ask !== voiceAsk) return; // cancelled
    if (chunks.length) {
      const voice = await toDataUrl(new Blob(chunks, { type: recorder.mimeType }));
      if (ask !== voiceAsk) return;
      voiceDraft = voice;
      voiceStatus('Recorded. Play it back, then save the family member.');
    } else {
      voiceStatus('Nothing was recorded. Please try again.');
    }
    updateVoiceButtons();
  };
  voiceRecorder = recorder;
  recorder.start();
  tick();
  updateVoiceButtons();
}

function stopRecording() {
  if (voiceRecorder && voiceRecorder.state !== 'inactive') voiceRecorder.stop();
}

// Stop and throw the recording away (leaving the page or clearing the form).
function cancelRecording() {
  voiceAsk++;
  voiceStarting = false;
  const recorder = voiceRecorder;
  voiceRecorder = null;
  if (recorder && recorder.state !== 'inactive') { recorder.stop(); voiceStatus(''); }
  updateVoiceButtons();
}

async function uploadVoice(file) {
  if (!file) return;
  if (!file.type.startsWith('audio/')) { voiceStatus('Please choose an audio file.'); return; }
  if (file.size > VOICE_MAX_FILE_BYTES) {
    voiceStatus('That file is too big. Please use a message of about ' + VOICE_MAX_SECONDS + ' seconds.');
    return;
  }
  const ask = ++voiceAsk;
  const voice = await toDataUrl(file);
  if (ask !== voiceAsk) return;
  voiceDraft = voice;
  voiceStatus('Audio file added. Play it back, then save the family member.');
  updateVoiceButtons();
}

function stopVoice() {
  if (voicePlayer) { voicePlayer.pause(); voicePlayer = null; }
  if ('speechSynthesis' in window) speechSynthesis.cancel();
}

function playVoice(voice) {
  stopVoice();
  const player = new Audio(voice);
  voicePlayer = player;
  player.play().catch(() => {
    if (voicePlayer === player) alert('This voice message could not be played.');
  });
}

// The "Hear Sarah's message" button, or nothing when there is no message.
function voiceButton(p, id) {
  return p.voice ? '<button class="primary voice-button" id="' + id + '">♥ Hear ' + esc(p.name) + '\'s message</button>' : '';
}

$('voiceRecord').onclick = startRecording;
$('voiceStop').onclick = () => { stopRecording(); $('formStatus').textContent = ''; };
$('voicePlay').onclick = () => playVoice(voiceDraft);
$('voiceRemove').onclick = () => {
  stopVoice();
  setVoiceDraft(null);
  voiceStatus('Voice message removed. Save to keep this change.');
};
$('voiceFile').onchange = e => { const f = e.target.files[0]; e.target.value = ''; uploadVoice(f); };
$('profileDialog').addEventListener('close', stopVoice);
window.addEventListener('pagehide', () => { cancelRecording(); stopVoice(); });
updateVoiceButtons();
