/* Fenêtres modales : <button data-dialog-open="id"> ouvre le <dialog id="id">, [data-dialog-close] et le clic sur le fond le ferment.
   Le focus revient au bouton d'ouverture ; Échap ferme (comportement natif de <dialog>). */
(function(){
  document.addEventListener('click', function(e){
    var ouvrir = e.target.closest('[data-dialog-open]');
    if(ouvrir){
      var d = document.getElementById(ouvrir.getAttribute('data-dialog-open'));
      if(d && d.showModal){ d.__retour = ouvrir; d.showModal(); }
      return;
    }
    var fermer = e.target.closest('[data-dialog-close]');
    if(fermer){ var dl = fermer.closest('dialog'); if(dl) dl.close(); return; }
    if(e.target.tagName === 'DIALOG'){ e.target.close(); } /* clic sur le fond */
  });
  document.addEventListener('close', function(e){
    var d = e.target; if(d && d.tagName === 'DIALOG' && d.__retour){ d.__retour.focus(); }
  }, true);
})();
