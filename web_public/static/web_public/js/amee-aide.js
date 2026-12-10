/* Aide rapide : ouvre et ferme le panneau des questions fréquentes (clavier compris). */
(function () {
  var zone = document.querySelector('[data-aide]');
  if (!zone) return;
  var ouvrir = zone.querySelector('[data-aide-ouvrir]');
  var panneau = zone.querySelector('.aide-panneau');
  var fermer = zone.querySelector('[data-aide-fermer]');
  if (!ouvrir || !panneau) return;
  function basculer(visible) {
    panneau.hidden = !visible;
    ouvrir.setAttribute('aria-expanded', visible ? 'true' : 'false');
    if (visible) { var premier = panneau.querySelector('summary'); if (premier) premier.focus(); } else { ouvrir.focus(); }
  }
  ouvrir.addEventListener('click', function () { basculer(panneau.hidden); });
  if (fermer) fermer.addEventListener('click', function () { basculer(false); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !panneau.hidden) basculer(false); });
})();
