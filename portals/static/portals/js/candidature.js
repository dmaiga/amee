/* Candidature consultant : étapes, lignes répétables (langues, certifications), champs « Autre », récapitulatif.
   Le formulaire reste utilisable sans ce script : toutes les étapes y sont lisibles à la suite
   (voir l'attribut hidden posé sur les étapes 2 à 5 dans le gabarit, retiré ici seulement si le script démarre). */
(function () {
  "use strict";

  var racine = document.querySelector("[data-candidature]");
  if (!racine) return;
  var formulaire = racine.querySelector("#multistep-form");
  var etapes = Array.prototype.slice.call(racine.querySelectorAll("[data-etape]"));
  var etiquettes = racine.querySelectorAll("[data-etapes] .step");
  var precedent = racine.querySelector("[data-precedent]");
  var suivant = racine.querySelector("[data-suivant]");
  var envoyer = racine.querySelector("[data-envoyer]");
  var total = etapes.length;
  var courante = 1;

  // ---------- Étapes ----------
  function afficher() {
    etapes.forEach(function (section) {
      var numero = parseInt(section.getAttribute("data-etape"), 10);
      if (numero === courante) section.removeAttribute("hidden");
      else section.setAttribute("hidden", "");
    });
    etiquettes.forEach(function (etiquette, index) {
      etiquette.classList.toggle("step-primary", index + 1 <= courante);
      etiquette.classList.toggle("is-done", index + 1 < courante);
      etiquette.classList.toggle("is-current", index + 1 === courante);
      if (index + 1 === courante) etiquette.setAttribute("aria-current", "step"); else etiquette.removeAttribute("aria-current");
    });
    precedent.classList.toggle("invisible", courante === 1);
    suivant.classList.toggle("hidden", courante === total);
    envoyer.classList.toggle("hidden", courante !== total);
    if (courante === total) recapituler();
  }

  function aller(numero) {
    courante = Math.max(1, Math.min(total, numero));
    afficher();
    window.scrollTo(0, 0);
  }

  // Les champs obligatoires de l'étape en cours sont vérifiés avant de passer à la suivante.
  function etapeValide() {
    var section = etapes[courante - 1];
    var champs = section.querySelectorAll("[required]");
    for (var i = 0; i < champs.length; i++) {
      if (champs[i].closest(".hidden")) continue;
      if (!champs[i].checkValidity()) { champs[i].reportValidity(); return false; }
    }
    return true;
  }

  suivant.addEventListener("click", function () { if (etapeValide()) aller(courante + 1); });
  precedent.addEventListener("click", function () { aller(courante - 1); });

  // Après une erreur du serveur, on ouvre l'étape qui porte la première erreur.
  (function () {
    for (var i = 0; i < etapes.length; i++) {
      if (etapes[i].querySelector(".amee-champ-message, .amee-champ-erreur")) {
        courante = parseInt(etapes[i].getAttribute("data-etape"), 10);
        return;
      }
    }
  })();

  // ---------- Lignes répétables ----------
  function basculer(ligne, selecteur, afficherSi) {
    var bloc = ligne.querySelector(selecteur);
    if (bloc) bloc.classList.toggle("hidden", !afficherSi);
  }

  function pilotes(conteneur) {
    // « Nom de la langue » seulement pour « Autre langue » ; intitulé libre seulement pour « Autre certification ».
    conteneur.addEventListener("change", function (evenement) {
      var cible = evenement.target;
      var ligne = cible.closest("[data-ligne]");
      if (!ligne) return;
      if (/-langue$/.test(cible.name)) basculer(ligne, "[data-nom-autre]", cible.value === "autre");
      if (/-certification_choix$/.test(cible.name)) basculer(ligne, "[data-intitule-autre]", cible.value === "autre");
    });
    conteneur.addEventListener("click", function (evenement) {
      var bouton = evenement.target.closest("[data-retirer-ligne]");
      if (!bouton) return;
      var ligne = bouton.closest("[data-ligne]");
      var suppression = ligne.querySelector('input[type="checkbox"][name$="-DELETE"]');
      if (suppression) suppression.checked = true;
      ligne.classList.add("hidden");
      ligne.setAttribute("data-retiree", "");
    });
  }

  racine.querySelectorAll("[data-lignes]").forEach(function (conteneur) {
    pilotes(conteneur);
    var famille = conteneur.getAttribute("data-lignes");
    var ajouter = racine.querySelector('[data-ajouter="' + famille + '"]');
    var modele = racine.querySelector('[data-modele="' + famille + '"]');
    var jeu = conteneur.closest("fieldset");
    var compteur = jeu && jeu.querySelector('input[name$="-TOTAL_FORMS"]');
    if (!ajouter || !modele || !compteur) return;
    ajouter.addEventListener("click", function () {
      var index = parseInt(compteur.value, 10);
      var enveloppe = document.createElement("div");
      enveloppe.innerHTML = modele.innerHTML.replace(/__prefix__/g, index).trim();
      var ligne = enveloppe.firstElementChild;
      conteneur.appendChild(ligne);
      compteur.value = index + 1;
      var premier = ligne.querySelector("select, input:not([type=hidden])");
      if (premier) premier.focus();
    });
  });

  // ---------- Ancienne saisie de zone : reprise dans la zone « Autre » ----------
  racine.querySelectorAll("[data-reprendre-zone-legacy]").forEach(function (bouton) {
    bouton.addEventListener("click", function () {
      var zone = document.getElementById("id_zones_autres");
      if (!zone) return;
      var valeur = bouton.getAttribute("data-reprendre-zone-legacy");
      zone.value = zone.value ? zone.value + "\n" + valeur : valeur;
      zone.dispatchEvent(new Event("input", { bubbles: true }));
      zone.focus();
    });
  });

  // ---------- Récapitulatif ----------
  var configuration = JSON.parse(document.getElementById("recap-config").textContent);
  var recap = racine.querySelector("[data-recap]");
  var modeleRecap = racine.querySelector("[data-modele-recap]");
  var modeleLigne = racine.querySelector("[data-modele-recap-ligne]");

  function champ(nom) { return formulaire.elements[nom]; }

  function texte(option) { return option && option.textContent ? option.textContent.trim() : ""; }

  function lignesActives(famille) {
    return Array.prototype.filter.call(racine.querySelectorAll('[data-lignes="' + famille + '"] [data-ligne]'), function (ligne) {
      return !ligne.hasAttribute("data-retiree");
    });
  }

  function valeur(c) {
    if (c.type === "langues") {
      return lignesActives("langues").map(function (ligne) {
        var langue = ligne.querySelector('select[name$="-langue"]');
        if (!langue || !langue.value) return "";
        var niveau = ligne.querySelector('select[name$="-niveau"]');
        // « Maîtrise ou langue maternelle » est abrégé en « maîtrise » dans le récapitulatif.
        var libelleNiveau = niveau && niveau.value ? " (" + texte(niveau.options[niveau.selectedIndex]).split(" ou ")[0].toLowerCase() + ")" : "";
        if (langue.value === "autre") {
          var nom = ligne.querySelector('input[name$="-nom_autre"]');
          return (nom && nom.value.trim() ? nom.value.trim() : "Autre langue") + libelleNiveau;
        }
        return texte(langue.options[langue.selectedIndex]) + libelleNiveau;
      }).filter(Boolean).join(", ");
    }
    if (c.type === "certifications") {
      return lignesActives("certifications").map(function (ligne) {
        var choix = ligne.querySelector('select[name$="-certification_choix"]');
        if (!choix || !choix.value) return "";
        if (choix.value === "autre") {
          var intitule = ligne.querySelector('input[name$="-intitule"]');
          return intitule && intitule.value.trim() ? intitule.value.trim() : "Autre certification";
        }
        return texte(choix.options[choix.selectedIndex]);
      }).filter(Boolean).join(", ");
    }
    var element = champ(c.name);
    if (!element) return "";
    if (c.type === "check") return element.checked ? "Oui" : "Non";
    if (c.type === "multi") return Array.prototype.map.call(element.selectedOptions, texte).join(", ");
    if (c.type === "select") return element.value ? texte(element.options[element.selectedIndex]) : "";
    if (c.type === "file") {
      if (element.files && element.files[0]) return element.files[0].name;
      return c.existant ? "Fichier déjà enregistré" : "";
    }
    return (element.value || "").trim();
  }

  function recapituler() {
    recap.innerHTML = "";
    configuration.forEach(function (section) {
      var bloc = modeleRecap.content.firstElementChild.cloneNode(true);
      bloc.querySelector("[data-recap-titre]").textContent = section.titre;
      bloc.querySelector("[data-recap-modifier]").addEventListener("click", function () { aller(section.etape); });
      var liste = bloc.querySelector("[data-recap-lignes]");
      section.champs.forEach(function (c) {
        var ligne = modeleLigne.content.firstElementChild.cloneNode(true);
        ligne.querySelector("dt").textContent = c.label + " :";
        ligne.querySelector("dd").textContent = valeur(c) || "—";
        liste.appendChild(ligne);
      });
      recap.appendChild(bloc);
    });
  }

  afficher();
})();
