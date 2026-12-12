/* Liste déroulante + étiquettes retirables (theme.widgets.ListeEtiquettes).
   Le <select multiple> natif reste la source des valeurs : sans JavaScript, il fonctionne tel quel. */
(function () {
  "use strict";

  function initialiser(racine) {
    var natif = racine.querySelector("select");
    var zone = racine.querySelector("[data-etiquettes]");
    var compteur = racine.querySelector("[data-etiquettes-compteur]");
    var modele = racine.querySelector("[data-modele-etiquette]");
    if (!natif || !zone || !modele) return;

    var maximum = parseInt(racine.getAttribute("data-maximum") || "0", 10);
    var cibleAutre = racine.getAttribute("data-autre");
    var libelleAutre = racine.getAttribute("data-libelle-autre") || "Autre";
    var zoneAutre = cibleAutre ? document.getElementById(cibleAutre) : null;
    var blocAutre = zoneAutre ? (zoneAutre.closest("[data-bloc-autre]") || zoneAutre.closest(".field, .amee-champ") || zoneAutre) : null;

    // Le sélecteur visible : un seul choix à la fois, qui ajoute une étiquette.
    var selecteur = document.createElement("select");
    selecteur.className = "amee-etiquettes-choix";
    selecteur.setAttribute("aria-label", natif.getAttribute("data-libelle") || "Ajouter à la sélection");
    natif.setAttribute("hidden", "");
    natif.insertAdjacentElement("afterend", selecteur);

    function selectionnees() {
      return Array.prototype.filter.call(natif.options, function (o) { return o.selected; });
    }

    function autreOuvert() {
      return !!(zoneAutre && (racine.dataset.autreOuvert === "1" || zoneAutre.value.trim() !== ""));
    }

    function majBlocAutre() {
      if (!blocAutre) return;
      if (autreOuvert()) { blocAutre.removeAttribute("hidden"); blocAutre.classList.remove("hidden"); }
      else { blocAutre.setAttribute("hidden", ""); blocAutre.classList.add("hidden"); }
    }

    function rendre() {
      var choisies = selectionnees();
      var atteint = maximum > 0 && choisies.length >= maximum;

      zone.innerHTML = "";
      choisies.forEach(function (option) {
        var etiquette = modele.content.firstElementChild.cloneNode(true);
        etiquette.querySelector("[data-texte]").textContent = option.text;
        var bouton = etiquette.querySelector("[data-retirer]");
        bouton.setAttribute("aria-label", "Retirer " + option.text);
        bouton.addEventListener("click", function () {
          option.selected = false;
          rendre();
          selecteur.focus();
        });
        zone.appendChild(etiquette);
      });

      selecteur.innerHTML = "";
      var invite = document.createElement("option");
      invite.value = "";
      invite.textContent = atteint ? "Maximum atteint" : "Choisir dans la liste…";
      selecteur.appendChild(invite);
      Array.prototype.forEach.call(natif.options, function (option) {
        if (option.selected || !option.value) return;
        var copie = document.createElement("option");
        copie.value = option.value;
        copie.textContent = option.text;
        selecteur.appendChild(copie);
      });
      if (zoneAutre && !autreOuvert()) {
        var autre = document.createElement("option");
        autre.value = "__autre__";
        autre.textContent = libelleAutre + "…";
        selecteur.appendChild(autre);
      }
      selecteur.disabled = atteint && !(zoneAutre && !autreOuvert());

      if (compteur && maximum > 0) {
        compteur.hidden = false;
        compteur.textContent = choisies.length + " sur " + maximum + " choix maximum.";
      }
      majBlocAutre();
    }

    selecteur.addEventListener("change", function () {
      var valeur = selecteur.value;
      if (valeur === "__autre__") {
        racine.dataset.autreOuvert = "1";
        rendre();
        if (zoneAutre) zoneAutre.focus();
        return;
      }
      if (!valeur) return;
      Array.prototype.forEach.call(natif.options, function (option) {
        if (option.value === valeur) option.selected = true;
      });
      rendre();
      selecteur.focus();
    });

    if (zoneAutre) zoneAutre.addEventListener("input", majBlocAutre);
    rendre();
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-liste-etiquettes]").forEach(initialiser);
  });
})();
