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

  function ligneConversation(c) {
    var li = document.createElement('li');
    var a = document.createElement('a');
    a.href = c.url;
    a.className = 'card bg-base-100 border border-base-300 hover:border-primary/40';
    var corps = document.createElement('div');
    corps.className = 'card-body py-3 flex-row items-center justify-between gap-3';
    var gauche = document.createElement('div');
    gauche.className = 'min-w-0';
    var nom = document.createElement('p');
    nom.className = 'font-bold truncate';
    nom.textContent = c.nom;
    var extrait = document.createElement('p');
    extrait.className = 'text-sm opacity-70 truncate';
    extrait.textContent = c.extrait || 'Aucun message';
    gauche.appendChild(nom);
    gauche.appendChild(extrait);
    var droite = document.createElement('div');
    droite.className = 'text-right shrink-0';
    if (c.non_lus) {
      var badge = document.createElement('span');
      badge.className = 'badge badge-error badge-sm';
      badge.textContent = c.non_lus;
      droite.appendChild(badge);
    }
    var date = document.createElement('p');
    date.className = 'text-xs opacity-60';
    date.textContent = c.date;
    droite.appendChild(date);
    corps.appendChild(gauche);
    corps.appendChild(droite);
    a.appendChild(corps);
    li.appendChild(a);
    return li;
  }

  function majListe(conversations) {
    var liste = document.querySelector('[data-messagerie-liste]');
    if (!liste || !conversations.length) return;
    liste.replaceChildren.apply(liste, conversations.map(ligneConversation));
  }

  function tickEtat() {
    if (!urlEtat || !visible()) return;
    chercher(urlEtat).then(function (etat) {
      majBadges(etat.non_lus);
      majListe(etat.conversations);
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

    function carteMessage(m) {
      var carte = document.createElement('div');
      carte.className = 'card border ' + (m.moi ? 'bg-base-200 border-base-300 ml-10' : 'bg-base-100 border-primary/30 mr-10');
      carte.dataset.messageId = m.id;
      var corps = document.createElement('div');
      corps.className = 'card-body py-3 space-y-1';
      var entete = document.createElement('div');
      entete.className = 'flex justify-between gap-3 text-xs opacity-70';
      var qui = document.createElement('span');
      qui.className = 'font-semibold';
      qui.textContent = m.moi ? 'Vous' : document.querySelector('h1').textContent.trim();
      var quand = document.createElement('span');
      quand.textContent = m.date;
      entete.appendChild(qui);
      entete.appendChild(quand);
      corps.appendChild(entete);
      if (m.texte) {
        var p = document.createElement('p');
        p.className = 'text-sm';
        p.style.whiteSpace = 'pre-wrap';
        p.textContent = m.texte;
        corps.appendChild(p);
      }
      if (m.fichier) {
        var lien = document.createElement('a');
        lien.className = 'link link-primary text-sm';
        lien.href = m.fichier.url;
        lien.target = '_blank';
        lien.rel = 'noopener';
        lien.textContent = m.fichier.nom;
        corps.appendChild(lien);
      }
      carte.appendChild(corps);
      return carte;
    }

    function tickFil() {
      if (!visible()) return;
      chercher(fil.dataset.url + '?apres=' + dernier).then(function (donnees) {
        var vide = document.getElementById('messagerie-vide');
        donnees.messages.forEach(function (m) {
          if (m.id <= dernier) return;
          if (vide) { vide.remove(); vide = null; }
          fil.appendChild(carteMessage(m));
          dernier = m.id;
        });
        if (donnees.messages.length) window.scrollTo(0, document.body.scrollHeight);
        if (!donnees.ouverte) {
          var form = document.getElementById('messagerie-formulaire');
          if (form) form.remove();
        }
      }).catch(function () { clearInterval(minuteurFil); });
    }
    var minuteurFil = setInterval(tickFil, INTERVALLE_FIL_MS);
    window.scrollTo(0, document.body.scrollHeight);
  }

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
