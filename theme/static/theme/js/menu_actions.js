/* Menu « Actions » : bouton avec aria-haspopup, panneau role=menu, clavier complet. Marquer le conteneur avec data-menu. */
(function(){
  function init(root){
    root.querySelectorAll('[data-menu]').forEach(function(wrap){
      if(wrap.__ready) return; wrap.__ready = true;
      var btn = wrap.querySelector('[aria-haspopup="menu"]'), menu = wrap.querySelector('[role="menu"]');
      if(!btn || !menu) return;
      function items(){ return [].slice.call(menu.querySelectorAll('[role="menuitem"]:not([aria-disabled="true"])')); }
      function open(where){ menu.hidden = false; btn.setAttribute('aria-expanded','true'); var it = items(); var t = where === 'last' ? it[it.length-1] : it[0]; if(t) t.focus(); }
      function close(returnFocus){ menu.hidden = true; btn.setAttribute('aria-expanded','false'); if(returnFocus) btn.focus(); }
      btn.addEventListener('click', function(){ menu.hidden ? open() : close(true); });
      btn.addEventListener('keydown', function(e){
        if(e.key === 'ArrowDown' || e.key === 'Enter' || e.key === ' '){ e.preventDefault(); open(); }
        else if(e.key === 'ArrowUp'){ e.preventDefault(); open('last'); }
      });
      menu.addEventListener('keydown', function(e){
        var it = items(), i = it.indexOf(document.activeElement);
        if(e.key === 'ArrowDown'){ e.preventDefault(); it[(i+1) % it.length].focus(); }
        else if(e.key === 'ArrowUp'){ e.preventDefault(); it[(i-1+it.length) % it.length].focus(); }
        else if(e.key === 'Home'){ e.preventDefault(); it[0].focus(); }
        else if(e.key === 'End'){ e.preventDefault(); it[it.length-1].focus(); }
        else if(e.key === 'Escape'){ e.preventDefault(); close(true); }
        else if(e.key === 'Tab'){ close(false); }
      });
      document.addEventListener('click', function(e){ if(!wrap.contains(e.target)) close(false); });
    });
  }
  window.ameeMenus = init;
  document.addEventListener('DOMContentLoaded', function(){ init(document); });
})();
