(function () {
    'use strict';

    // Ouvre l'image d'un bouton [data-lightbox] en grand, dans la page ; Échap ou un clic sur le fond referme.
    document.addEventListener('click', function (event) {
        var dialog = document.getElementById('lightbox');
        if (!dialog || typeof dialog.showModal !== 'function') return;
        var bouton = event.target.closest('[data-lightbox]');
        if (bouton) {
            document.getElementById('lightbox-image').src = bouton.getAttribute('data-lightbox');
            dialog.showModal();
        } else if (event.target.closest('#lightbox-close') || event.target === dialog) {
            dialog.close();
        }
    });
})();
