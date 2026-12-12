/* Messagerie: badge de messages non lus, liste des conversations et fil rafraîchis à intervalle court (WSGI, pas de WebSocket). */
(function () {
  'use strict';

  var INTERVALLE_ETAT_MS = 20000;
  var INTERVALLE_FIL_MS = 8000;
  var script = document.currentScript;
  var urlEtat = script && script.dataset.etatUrl;

  function visible() { return document.visibilityState === 'visible'; }

  function chercher(url) {
    return fetch(url, { credentials: 'same-origin', headers: { 'X-Requested-With': 'XMLHttpRequest' } })
      .then(function (res) {
        var type = res.headers.get('content-type') || '';
        if (!res.ok || type.indexOf('application/json') < 0) throw new Error('réponse inattendue');
        return res.json();
      });
  }

  function majBadges(nombre) {
    document.querySelectorAll('[data-messagerie-badge]').forEach(function (el) {
      el.textContent = nombre;
      el.hidden = !nombre;
    });
  }

  function ligneConversation(c, actif) {
    var li = document.createElement('li');
    var a = document.createElement('a');
    a.href = c.url;
    a.className = 'conv' + (c.non_lus ? ' conv--unread' : '') + (String(c.id) === actif ? ' is-active' : '');
    var avatar = document.createElement('span');
    avatar.className = 'avatar';
    avatar.setAttribute('aria-hidden', 'true');
    avatar.textContent = (c.nom || '?').charAt(0);
    var main = document.createElement('div');
    main.className = 'conv__main';
    var haut = document.createElement('div');
    haut.className = 'conv__top';
    var nom = document.createElement('span');
    nom.className = 'conv__name';
    nom.textContent = c.nom;
    var temps = document.createElement('span');
    temps.className = 'conv__time';
    temps.textContent = c.date;
    haut.appendChild(nom);
    haut.appendChild(temps);
    var bas = document.createElement('div');
    bas.className = 'conv__last';
    var extrait = document.createElement('span');
    extrait.textContent = c.extrait;
    bas.appendChild(extrait);
    if (c.non_lus) {
      var badge = document.createElement('span');
      badge.className = 'count';
      badge.textContent = c.non_lus;
      bas.appendChild(badge);
    }
    main.appendChild(haut);
    main.appendChild(bas);
    a.appendChild(avatar);
    a.appendChild(main);
    li.appendChild(a);
    return li;
  }

  // La liste du serveur fait foi quand une recherche ou un filtre est actif : on ne la remplace jamais alors.
  function majListe(conversations) {
    var liste = document.querySelector('[data-messagerie-liste]');
    if (!liste || liste.dataset.filtre === '1' || !conversations.length) return;
    var actif = liste.dataset.actif || '';
    liste.replaceChildren.apply(liste, conversations.map(function (c) { return ligneConversation(c, actif); }));
  }

  function majTotal(conversations) {
    var total = conversations.filter(function (c) { return c.non_lus; }).length;
    document.querySelectorAll('[data-messagerie-total]').forEach(function (el) { el.textContent = total; });
  }

  function tickEtat() {
    if (!urlEtat || !visible()) return;
    chercher(urlEtat).then(function (etat) {
      majBadges(etat.non_lus);
      majListe(etat.conversations);
      majTotal(etat.conversations);
    }).catch(function () { clearInterval(minuteurEtat); });
  }

  var minuteurEtat = null;
  if (urlEtat) {
    minuteurEtat = setInterval(tickEtat, INTERVALLE_ETAT_MS);
    document.addEventListener('visibilitychange', function () { if (visible()) tickEtat(); });
  }

  // ----- fil d'une conversation -----
  var fil = document.getElementById('messagerie-fil');
  if (fil) {
    var dernier = parseInt(fil.dataset.dernier, 10) || 0;

    var nomAutre = (document.getElementById('messagerie-nom') || {}).textContent || '';
    var dernierJour = (function () { var b = fil.querySelectorAll('[data-jour]'); return b.length ? b[b.length - 1].dataset.jour : ''; })();

    function carteMessage(m) {
      var bulle = document.createElement('div');
      bulle.className = 'bubble' + (m.moi ? ' bubble--me' : '');
      bulle.dataset.messageId = m.id;
      bulle.dataset.jour = m.jour;
      if (m.texte) {
        var t = document.createElement('span');
        t.style.whiteSpace = 'pre-wrap';
        t.textContent = m.texte;
        bulle.appendChild(t);
      }
      if (m.fichier) {
        var lien = document.createElement('a');
        lien.href = m.fichier.url;
        lien.target = '_blank';
        lien.rel = 'noopener';
        lien.textContent = m.fichier.nom;
        bulle.appendChild(lien);
      }
      var petit = document.createElement('small');
      petit.textContent = (m.moi ? '' : nomAutre.trim() + ', ') + m.heure;
      bulle.appendChild(petit);
      return bulle;
    }

    function ajouter(m) {
      if (m.jour !== dernierJour) {
        var jour = document.createElement('span');
        jour.className = 'daymark';
        jour.textContent = m.jour;
        fil.appendChild(jour);
        dernierJour = m.jour;
      }
      fil.appendChild(carteMessage(m));
    }

    function enBas() { fil.scrollTop = fil.scrollHeight; }

    function tickFil() {
      if (!visible()) return;
      chercher(fil.dataset.url + '?apres=' + dernier).then(function (donnees) {
        var vide = document.getElementById('messagerie-vide');
        donnees.messages.forEach(function (m) {
          if (m.id <= dernier) return;
          if (vide) { vide.remove(); vide = null; }
          ajouter(m);
          dernier = m.id;
        });
        if (donnees.messages.length) enBas();
        if (!donnees.ouverte) {
          var form = document.getElementById('messagerie-formulaire');
          if (form) form.remove();
        }
      }).catch(function () { clearInterval(minuteurFil); });
    }
    var minuteurFil = setInterval(tickFil, INTERVALLE_FIL_MS);
    enBas();

    // Rédaction : zone qui grandit, Ctrl/Cmd + Entrée pour envoyer, nom du fichier joint, brouillon gardé par conversation.
    var formulaire = document.getElementById('messagerie-formulaire');
    if (formulaire) {
      var zone = formulaire.querySelector('textarea');
      var cle = formulaire.dataset.brouillon;
      var fichierInput = formulaire.querySelector('input[type="file"]');
      var nomFichier = document.getElementById('composer-fichier');
      var aideFichier = nomFichier ? nomFichier.textContent : '';
      function ajuster() { zone.style.height = 'auto'; zone.style.height = Math.min(zone.scrollHeight + 2, 200) + 'px'; }
      try { if (!zone.value) zone.value = localStorage.getItem(cle) || ''; } catch (e) {}
      ajuster();
      zone.addEventListener('input', function () { ajuster(); try { localStorage.setItem(cle, zone.value); } catch (e) {} });
      zone.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); if (formulaire.requestSubmit) formulaire.requestSubmit(); else formulaire.submit(); }
      });
      if (fichierInput && nomFichier) {
        fichierInput.addEventListener('change', function () {
          nomFichier.textContent = fichierInput.files && fichierInput.files[0] ? fichierInput.files[0].name : aideFichier;
        });
      }
      formulaire.addEventListener('submit', function () { try { localStorage.removeItem(cle); } catch (e) {} });
    }
  }

  // Page restaurée depuis le cache du navigateur (retour arrière) : on recharge pour ne jamais montrer un état périmé.
  window.addEventListener('pageshow', function (e) { if (e.persisted && document.querySelector('[data-messagerie-liste], #messagerie-fil')) window.location.reload(); });

  // Contrôle de taille avant envoi (le serveur reste la référence).
  document.querySelectorAll('input[type="file"][data-max-mb]').forEach(function (input) {
    input.addEventListener('change', function () {
      var fichier = input.files && input.files[0];
      var max = parseFloat(input.dataset.maxMb) * 1024 * 1024;
      if (fichier && max && fichier.size > max) {
        window.alert('Ce fichier dépasse ' + input.dataset.maxMb + ' Mo.');
        input.value = '';
      }
    });
  });
})();
