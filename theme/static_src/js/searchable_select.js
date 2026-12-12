/* Liste déroulante recherchable (motif combobox). Le <select> natif reste la source des valeurs. */
(function(){
  var n = 0;
  function norm(s){ return s.normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase(); }
  function enhance(sel){
    if(sel.__ready) return; sel.__ready = true; n++;
    var id = (sel.id || 'ss') + '-' + n;
    var wrap = document.createElement('div'); wrap.className = 'combo';
    var input = document.createElement('input');
    input.type = 'text'; input.id = id; input.className = 'input combo__input'; input.autocomplete = 'off';
    input.setAttribute('role','combobox'); input.setAttribute('aria-expanded','false');
    input.setAttribute('aria-autocomplete','list'); input.setAttribute('aria-controls', id+'-list');
    var list = document.createElement('ul'); list.id = id+'-list'; list.className = 'combo__list'; list.setAttribute('role','listbox'); list.hidden = true;
    var lab = sel.id && document.querySelector('label[for="'+sel.id+'"]'); if(lab) lab.htmlFor = id;
    var opts = [].map.call(sel.options, function(o, i){ return {i:i, v:o.value, t:o.text}; });
    var shown = [], active = -1;
    function current(){ var o = sel.options[sel.selectedIndex]; return o ? o.text : ''; }
    function render(q){
      var f = norm(q||''); shown = opts.filter(function(o){ return !f || norm(o.t).indexOf(f) > -1; });
      list.innerHTML = '';
      if(!shown.length){ var m = document.createElement('li'); m.className = 'combo__msg'; m.setAttribute('role','presentation'); m.textContent = 'Aucun résultat pour « '+q+' »'; list.appendChild(m); active = -1; input.removeAttribute('aria-activedescendant'); return; }
      shown.forEach(function(o, k){
        var li = document.createElement('li'); li.id = id+'-o'+k; li.className = 'combo__opt'; li.setAttribute('role','option');
        li.setAttribute('aria-selected', o.i === sel.selectedIndex ? 'true' : 'false'); li.textContent = o.t;
        li.addEventListener('mousedown', function(e){ e.preventDefault(); pick(k); });
        list.appendChild(li);
      });
      setActive(Math.max(0, shown.findIndex(function(o){ return o.i === sel.selectedIndex; })));
    }
    function setActive(k){
      active = k; [].forEach.call(list.children, function(li, j){ li.classList.toggle('is-active', j === k); });
      if(k > -1){ input.setAttribute('aria-activedescendant', id+'-o'+k); var el = list.children[k]; if(el && el.scrollIntoView) el.scrollIntoView({block:'nearest'}); }
    }
    function open(){ list.hidden = false; input.setAttribute('aria-expanded','true'); input.placeholder = current(); input.value = ''; render(''); }
    function close(){ list.hidden = true; input.setAttribute('aria-expanded','false'); input.removeAttribute('aria-activedescendant'); input.placeholder = ''; input.value = current(); }
    function pick(k){ var o = shown[k]; if(!o) return; sel.selectedIndex = o.i; sel.dispatchEvent(new Event('change',{bubbles:true})); close(); }
    input.addEventListener('focus', open); input.addEventListener('click', function(){ if(list.hidden) open(); });
    input.addEventListener('input', function(){ list.hidden = false; input.setAttribute('aria-expanded','true'); render(input.value); });
    input.addEventListener('keydown', function(e){
      if(e.key === 'ArrowDown'){ e.preventDefault(); if(list.hidden) open(); else setActive(Math.min(shown.length-1, active+1)); }
      else if(e.key === 'ArrowUp'){ e.preventDefault(); setActive(Math.max(0, active-1)); }
      else if(e.key === 'Enter'){ if(!list.hidden && active > -1){ e.preventDefault(); pick(active); } }
      else if(e.key === 'Escape'){ if(!list.hidden){ e.preventDefault(); close(); } }
      else if(e.key === 'Tab'){ close(); }
    });
    input.addEventListener('blur', close);
    input.value = current();
    sel.hidden = true; sel.setAttribute('aria-hidden','true'); sel.tabIndex = -1;
    if(sel.disabled) input.disabled = true;
    var parent = sel.parentNode; parent.insertBefore(wrap, sel); wrap.appendChild(input); wrap.appendChild(list); wrap.appendChild(sel);
  }
  window.ameeSearchable = function(root){ (root||document).querySelectorAll('select.js-searchable').forEach(enhance); };
  document.addEventListener('DOMContentLoaded', function(){ window.ameeSearchable(document); });
})();
