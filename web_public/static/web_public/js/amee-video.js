(function () {
    'use strict';

    var dialog = null;
    var stage = null;
    var title = null;

    function ouvrir(bouton) {
        dialog = dialog || document.getElementById('video-dialog');
        if (!dialog || typeof dialog.showModal !== 'function') return;
        stage = document.getElementById('video-dialog-stage');
        title = document.getElementById('video-dialog-title');
        title.textContent = bouton.getAttribute('data-video-title') || '';
        stage.textContent = '';

        var embed = bouton.getAttribute('data-video-embed');
        var fichier = bouton.getAttribute('data-video-file');
        var lecteur;
        if (embed) {
            // Le fournisseur n'est contacté qu'au clic (rien n'est chargé avant)
            lecteur = document.createElement('iframe');
            lecteur.src = embed + (embed.indexOf('?') === -1 ? '?' : '&') + 'autoplay=1';
            lecteur.title = title.textContent;
            lecteur.setAttribute('allow', 'autoplay; fullscreen; picture-in-picture; encrypted-media');
            lecteur.setAttribute('allowfullscreen', '');
            lecteur.setAttribute('referrerpolicy', 'strict-origin-when-cross-origin');
        } else if (fichier) {
            lecteur = document.createElement('video');
            lecteur.src = fichier;
            lecteur.controls = true;
            lecteur.autoplay = true;
            lecteur.setAttribute('playsinline', '');
        } else {
            return;
        }
        stage.appendChild(lecteur);
        dialog.showModal();
    }

    function fermer() {
        if (!dialog) return;
        stage.textContent = '';   // arrête la lecture
        if (dialog.open) dialog.close();
    }

    document.addEventListener('click', function (event) {
        var bouton = event.target.closest('[data-video-embed], [data-video-file]');
        if (bouton) {
            ouvrir(bouton);
            return;
        }
        if (event.target.closest('#video-dialog-close')) {
            fermer();
        } else if (dialog && event.target === dialog) {
            fermer();   // clic sur le fond
        }
    });
    document.addEventListener('close', function (event) {
        if (event.target && event.target.id === 'video-dialog' && stage) stage.textContent = '';
    }, true);
})();
