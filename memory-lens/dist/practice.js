'use strict';
// "Who is this?" practice. It uses spaced retrieval: people the patient recognises are
// asked less and less often, and people they find hard come back sooner.
// Loaded after app.js and voice.js and uses their helpers.

const PRACTICE_KEY = 'memory-lens-practice';
const PRACTICE_MAX_QUESTIONS = 6;
const PRACTICE_MAX_DAYS = 30;

let practiceQueue = [];          // people still to ask in this session
let practiceAsked = 0;
let practiceHelped = new Set();  // people who needed help in this session

// Saved per person: { interval: days, due: time, last: time last recognised, needsHelp: true/false }
function loadPractice() {
  try {
    const saved = JSON.parse(localStorage.getItem(PRACTICE_KEY));
    return saved && typeof saved === 'object' && !Array.isArray(saved) ? saved : {};
  } catch { return {}; }
}

function savePractice(all) {
  // forget people who were removed from the family list
  for (const id of Object.keys(all)) if (!profiles.some(p => p.id === id)) delete all[id];
  try { localStorage.setItem(PRACTICE_KEY, JSON.stringify(all)); } catch (e) { console.warn('Practice not saved', e); }
}

// Midnight at the start of the day that is `days` from today, so "tomorrow" means any time tomorrow.
function dayFromNow(days) {
  const d = new Date();
  d.setHours(0, 0, 0, 0);
  d.setDate(d.getDate() + days);
  return d.getTime();
}

function recordAnswer(p, recognised) {
  const all = loadPractice();
  const before = all[p.id];
  const next = { interval: 1, due: dayFromNow(1), last: before?.last || null, needsHelp: !recognised };
  if (recognised) {
    next.last = Date.now();
    // Double the gap, unless this person needed help earlier in this session.
    if (before && !practiceHelped.has(p.id)) next.interval = Math.min(PRACTICE_MAX_DAYS, before.interval * 2);
    next.due = dayFromNow(next.interval);
  } else {
    practiceHelped.add(p.id);
  }
  all[p.id] = next;
  savePractice(all);
}

function shuffle(list) {
  const a = [...list];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function who(p) {
  return p.relationship === 'Other' ? p.name : p.name + ', your ' + p.relationship.toLowerCase();
}

function say(text) {
  stopVoice();
  if (!('speechSynthesis' in window)) return;
  const u = new SpeechSynthesisUtterance(text);
  u.rate = .82;
  u.lang = 'en-US';
  speechSynthesis.speak(u);
}

function practiceMessage(title, text, buttonText, onClick) {
  $('practiceCard').innerHTML = '<span class="result-icon two">♡</span><h3 tabindex="-1">' + esc(title) + '</h3><p>' + esc(text) +
    '</p><button class="' + (onClick ? 'primary' : 'outline') + '" id="practiceAction">' + esc(buttonText) + '</button>';
  $('practiceAction').onclick = onClick || (() => show('album'));
}

function startPractice(everyone = false) {
  practiceAsked = 0;
  practiceHelped = new Set();
  if (new Set(profiles.map(p => p.name)).size < 2) {
    practiceMessage('Let’s add your family first.', 'Ask your caregiver to add family members first.', 'View my people');
    return;
  }
  const all = loadPractice();
  const due = p => all[p.id]?.due || 0;
  const ready = shuffle(profiles).filter(p => everyone || due(p) <= Date.now());
  practiceQueue = ready.sort((a, b) => due(a) - due(b)).slice(0, PRACTICE_MAX_QUESTIONS);
  if (!practiceQueue.length) {
    practiceMessage('You’re all done for today.', 'You can come back tomorrow, or practise a little more now.', 'Practise anyway', () => startPractice(true));
    return;
  }
  askNext();
}

function askNext() {
  stopVoice();
  if (!practiceQueue.length || practiceAsked >= PRACTICE_MAX_QUESTIONS) {
    practiceMessage('Well done.', 'You can practise again later.', 'View my people');
    $('practiceCard').querySelector('h3').focus();
    return;
  }
  const p = practiceQueue.shift();
  practiceAsked++;
  const photo = p.photos[Math.floor(Math.random() * p.photos.length)];
  const others = shuffle([...new Set(profiles.map(x => x.name))].filter(n => n !== p.name)).slice(0, 2);
  $('practiceCard').innerHTML = '<img class="practice-photo" src="' + esc(photo) + '" alt="A member of your family">' +
    '<h3 tabindex="-1">Who is this?</h3><div class="practice-names">' +
    shuffle([p.name, ...others]).map(n => '<button class="outline" data-name="' + esc(n) + '">' + esc(n) + '</button>').join('') +
    '</div><button class="practice-help" id="practiceHelp">Help me remember</button>';
  $('practiceCard').querySelectorAll('[data-name]').forEach(b => { b.onclick = () => answer(p, photo, b.dataset.name === p.name); });
  $('practiceHelp').onclick = () => answer(p, photo, false);
  $('practiceCard').querySelector('h3').focus();
}

function answer(p, photo, recognised) {
  recordAnswer(p, recognised);
  // Someone who needed help comes back after two other people.
  if (!recognised) practiceQueue.splice(2, 0, p);
  const title = recognised ? 'Yes, that’s ' + who(p) + '.' : 'This is ' + who(p) + '.';
  const extra = recognised ? '' : 'Let’s remember together.';
  $('practiceCard').innerHTML = '<img class="practice-photo" src="' + esc(photo) + '" alt="' + esc(p.name) + '">' +
    '<h3 tabindex="-1">' + esc(title) + '</h3>' + (extra ? '<p>' + extra + '</p>' : '') +
    (p.memory ? '<p>' + esc(p.memory) + '</p>' : '') + voiceButton(p, 'practiceVoice') +
    '<button class="' + (p.voice ? 'outline' : 'primary') + '" id="practiceNext">Next</button>';
  if (p.voice) $('practiceVoice').onclick = () => playVoice(p.voice);
  $('practiceNext').onclick = askNext;
  $('practiceCard').querySelector('h3').focus();
  say([title, extra, p.memory].filter(Boolean).join(' '));
}

// The list in Caregiver settings.
function renderProgress() {
  const all = loadPractice();
  $('practiceProgress').innerHTML = profiles.map(p => {
    const r = all[p.id];
    const last = r?.last ? 'last recognised: ' + new Date(r.last).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }) : '';
    const text = !r ? 'not practised yet' : r.needsHelp ? 'still practising' + (last ? ' (' + last + ')' : '') : last;
    return '<div class="manage-row"><div class="info"><strong>' + esc(p.name) + '</strong><div class="muted">' + esc(text) + '</div></div></div>';
  }).join('') || '<p>No profiles yet.</p>';
}

$('practiceTab').onclick = () => show('practice');
