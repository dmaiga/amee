/* ==========================================================================
   AMEE - Outils de formulaires (site public, inscription, connexion)

   1. Brouillon: un formulaire marqué data-draft="nom" garde sa saisie sur
      l'appareil (texte dans localStorage, fichiers dans IndexedDB) et la
      restaure après une erreur de validation ou un rechargement.
      Le brouillon expire après 24 h, s'efface sur demande, et à la réussite
      (message Django porté par data-clear-draft="nom").
   2. Fichiers: un champ <input type="file" data-accept="pdf,doc" data-max-mb="10">
      est contrôlé dès le choix du fichier (extension et taille).

   Ce contrôle est un confort: la vérification qui fait foi reste côté serveur.
   Aucun mot de passe ni champ de type password/hidden n'est jamais conservé.
   ========================================================================== */
(function () {
  'use strict';

  var PREFIX = 'amee:draft:';
  var DB_NAME = 'amee-drafts';
  var STORE = 'files';
  var TTL_MS = 24 * 60 * 60 * 1000;
  var SKIP_TYPES = ['hidden', 'password', 'file', 'submit', 'button', 'reset', 'image'];

  // ---------- Stockage (tolérant aux navigateurs qui le refusent) ----------
  function readDraft(name) {
    try {
      var raw = window.localStorage.getItem(PREFIX + name);
      if (!raw) return null;
      var draft = JSON.parse(raw);
      if (!draft || Date.now() - draft.t > TTL_MS) { clearDraft(name); return null; }
      return draft;
    } catch (e) { return null; }
  }
  function writeDraft(name, draft) {
    try { window.localStorage.setItem(PREFIX + name, JSON.stringify(draft)); } catch (e) { /* quota ou mode privé */ }
  }

  function openDb() {
    return new Promise(function (resolve, reject) {
      if (!window.indexedDB) { reject(new Error('IndexedDB indisponible')); return; }
      var req = window.indexedDB.open(DB_NAME, 1);
      req.onupgradeneeded = function () { req.result.createObjectStore(STORE); };
      req.onsuccess = function () { resolve(req.result); };
      req.onerror = function () { reject(req.error); };
    });
  }
  function withStore(mode, work) {
    return openDb().then(function (db) {
      return new Promise(function (resolve, reject) {
        var tx = db.transaction(STORE, mode);
        var result = work(tx.objectStore(STORE));
        tx.oncomplete = function () { db.close(); resolve(result && 'result' in result ? result.result : undefined); };
        tx.onerror = function () { db.close(); reject(tx.error); };
      });
    });
  }
  function putFile(key, file) {
    return withStore('readwrite', function (s) {
      return s.put({ blob: file, name: file.name, type: file.type, lastModified: file.lastModified }, key);
    });
  }
  function getFile(key) { return withStore('readonly', function (s) { return s.get(key); }); }
  function removeFile(key) { return withStore('readwrite', function (s) { return s.delete(key); }); }
  function removeAllFiles(name) {
    return withStore('readwrite', function (s) {
      return s.delete(window.IDBKeyRange.bound(name + ':', name + ':￿'));
    });
  }

  function clearDraft(name) {
    try { window.localStorage.removeItem(PREFIX + name); } catch (e) { /* ignoré */ }
    return removeAllFiles(name).catch(function () { /* ignoré */ });
  }

  // ---------- Contrôle des fichiers ----------
  function extensionOf(filename) {
    var i = filename.lastIndexOf('.');
    return i < 0 ? '' : filename.slice(i + 1).toLowerCase();
  }
  function errorSlot(input) {
    var field = input.closest('.field') || input.parentNode;
    var slot = field.querySelector('[data-upload-error]');
    if (!slot) {
      slot = document.createElement('span');
      slot.className = 'field__error';
      slot.setAttribute('role', 'alert');
      slot.setAttribute('data-upload-error', '');
      field.appendChild(slot);
    }
    return slot;
  }
  function checkFile(input) {
    var slot = errorSlot(input);
    slot.textContent = '';
    var file = input.files && input.files[0];
    if (!file) return true;
    var accept = (input.dataset.accept || '').split(',').map(function (x) { return x.trim().toLowerCase(); }).filter(Boolean);
    var maxMb = parseFloat(input.dataset.maxMb || '0');
    var problem = '';
    if (accept.length && accept.indexOf(extensionOf(file.name)) < 0) {
      problem = 'Format non autorisé. Formats acceptés : ' + accept.join(', ').toUpperCase() + '.';
    } else if (maxMb && file.size > maxMb * 1024 * 1024) {
      problem = 'Fichier trop volumineux (' + maxMb + ' Mo maximum).';
    }
    if (problem) { slot.textContent = problem; input.value = ''; return false; }
    return true;
  }

  // ---------- Brouillon d'un formulaire ----------
  function draftFields(form) {
    return Array.prototype.filter.call(form.elements, function (el) {
      return el.name && !el.disabled && SKIP_TYPES.indexOf(el.type) < 0;
    });
  }
  function fileInputs(form) {
    return Array.prototype.slice.call(form.querySelectorAll('input[type="file"][name]'));
  }

  function initDraft(form) {
    var name = form.dataset.draft;
    if (!name) return;
    var keepFiles = form.dataset.draftFiles !== 'none';
    var saved = readDraft(name) || { t: Date.now(), fields: {}, files: {} };
    if (!keepFiles) {
      saved.files = {};
      removeAllFiles(name).catch(function () { /* ancien brouillon indisponible */ });
    }
    var restored = false;

    // 1. restauration: les valeurs renvoyées par le serveur l'emportent sur le brouillon
    draftFields(form).forEach(function (el) {
      if (!(el.name in saved.fields)) return;
      var value = saved.fields[el.name];
      if (el.type === 'checkbox') { if (!el.checked && value) { el.checked = true; restored = true; } return; }
      if (el.type === 'radio') {
        // le groupe enregistre la valeur cochée ; on la recoche et on prévient les scripts de la page
        if (value && el.value === value && !el.checked) {
          el.checked = true; restored = true;
          el.dispatchEvent(new Event('change', { bubbles: true }));
        }
        return;
      }
      if (!el.value && value) { el.value = value; restored = true; }
    });

    var pending = (keepFiles ? fileInputs(form) : []).map(function (input) {
      var meta = saved.files[input.name];
      if (!meta || (input.files && input.files.length)) return Promise.resolve();
      return getFile(name + ':' + input.name).then(function (rec) {
        if (!rec || !window.DataTransfer) return;
        var file = new File([rec.blob], rec.name, { type: rec.type, lastModified: rec.lastModified });
        var dt = new DataTransfer();
        dt.items.add(file);
        input.files = dt.files;
        restored = true;
        showFileName(input, rec.name);
      }).catch(function () { /* ignoré */ });
    });

    Promise.all(pending).then(function () { if (restored) showNotice(form, name); });

    // 2. enregistrement
    var timer = null;
    function saveTexts() {
      saved.t = Date.now();
      draftFields(form).forEach(function (el) {
        if (el.type === 'radio') { if (el.checked) saved.fields[el.name] = el.value; return; }
        saved.fields[el.name] = el.type === 'checkbox' ? el.checked : el.value;
      });
      writeDraft(name, saved);
    }
    form.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(saveTexts, 400); });
    form.addEventListener('change', function (e) {
      var el = e.target;
      if (el.type === 'file') {
        if (!keepFiles) { checkFile(el); return; }
        var key = name + ':' + el.name;
        if (el.files && el.files[0] && checkFile(el)) {
          saved.files[el.name] = { name: el.files[0].name };
          putFile(key, el.files[0]).then(saveTexts).catch(saveTexts);
        } else if (!el.files || !el.files[0]) {
          delete saved.files[el.name];
          removeFile(key).then(saveTexts).catch(saveTexts);
        }
        return;
      }
      saveTexts();
    });
    form.addEventListener('submit', function () {
      try { window.sessionStorage.setItem(PREFIX + 'submitted', JSON.stringify({ name: name, path: window.location.pathname })); } catch (e) { /* ignoré */ }
    });
  }

  function showFileName(input, filename) {
    var field = input.closest('.field') || input.parentNode;
    var hint = field.querySelector('[data-draft-file]');
    if (!hint) {
      hint = document.createElement('span');
      hint.className = 'field__hint';
      hint.setAttribute('data-draft-file', '');
      field.appendChild(hint);
    }
    hint.textContent = 'Fichier conservé : ' + filename;
  }

  function showNotice(form, name) {
    if (form.querySelector('[data-draft-notice]')) return;
    var box = document.createElement('div');
    box.className = 'alert alert--info';
    box.setAttribute('data-draft-notice', '');
    box.setAttribute('role', 'status');
    var text = document.createElement('span');
    text.style.flex = '1';
    text.textContent = 'Brouillon repris depuis cet appareil (gardé 24 h).' + (form.dataset.draftFiles === 'none' ? ' Les fichiers sont à sélectionner à nouveau.' : '');
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'btn btn--secondary btn--sm';
    btn.textContent = 'Effacer le brouillon';
    btn.addEventListener('click', function () {
      clearDraft(name).then(function () {
        draftFields(form).forEach(function (el) { if (el.type === 'checkbox') el.checked = false; else el.value = ''; });
        fileInputs(form).forEach(function (i) { i.value = ''; var h = i.closest('.field'); if (h) { var f = h.querySelector('[data-draft-file]'); if (f) f.remove(); } });
        box.remove();
      });
    });
    box.appendChild(text);
    box.appendChild(btn);
    box.style.marginTop = '1rem';
    form.appendChild(box);
  }

  // ---------- Démarrage ----------
  function init() {
    document.querySelectorAll('[data-password-toggle]').forEach(function (button) {
      var input = document.getElementById(button.getAttribute('aria-controls'));
      if (!input || input.type !== 'password') return;
      button.addEventListener('click', function () {
        var showing = input.type === 'password';
        input.type = showing ? 'text' : 'password';
        button.setAttribute('aria-label', showing ? 'Masquer le mot de passe' : 'Afficher le mot de passe');
        button.setAttribute('aria-pressed', showing ? 'true' : 'false');
        var showIcon = button.querySelector('[data-password-icon="show"]');
        var hideIcon = button.querySelector('[data-password-icon="hide"]');
        if (showIcon) showIcon.hidden = showing;
        if (hideIcon) hideIcon.hidden = !showing;
      });
    });
    try {
      var submitted = JSON.parse(window.sessionStorage.getItem(PREFIX + 'submitted') || 'null');
      if (submitted) {
        if (submitted.path !== window.location.pathname || !document.querySelector('form[data-draft="' + submitted.name + '"]')) clearDraft(submitted.name);
        window.sessionStorage.removeItem(PREFIX + 'submitted');
      }
    } catch (e) { /* ignoré */ }
    // brouillon effacé quand l'envoi a réussi (message Django marqué data-clear-draft)
    document.querySelectorAll('[data-clear-draft]').forEach(function (el) { clearDraft(el.dataset.clearDraft); });
    document.querySelectorAll('form[data-draft]').forEach(initDraft);
    // contrôle des fichiers, y compris pour les formulaires sans brouillon
    document.querySelectorAll('input[type="file"][data-accept], input[type="file"][data-max-mb]').forEach(function (input) {
      input.addEventListener('change', function () { checkFile(input); });
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();

  window.AmeeForms = { clearDraft: clearDraft, checkFile: checkFile };
})();

/* Messages flottants : se referment seuls après quelques secondes (les erreurs restent jusqu'à fermeture). */
(function () {
  function fermer(el) {
    el.classList.add('is-closing');
    setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 300);
  }
  document.querySelectorAll('[data-toast]').forEach(function (el) {
    var bouton = el.querySelector('[data-toast-fermer]');
    if (bouton) bouton.addEventListener('click', function () { fermer(el); });
    if (!el.hasAttribute('data-toast-reste')) setTimeout(function () { fermer(el); }, 8000);
  });
})();

