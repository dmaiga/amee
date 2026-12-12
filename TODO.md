# TODO

Reste à faire. Les lots terminés (1 à 26) sont archivés dans [docs/archive/lots-livres.md](docs/archive/lots-livres.md) (13 à 17, 20, 25, 26) et [docs/archive/lots-livres-18-24.md](docs/archive/lots-livres-18-24.md) (18 à 24) ; leur détail est aussi dans l'historique git. Ce qui reste d'exploitation sur le serveur (tâches planifiées, réglages, validations) est dans [docs/audit/suivi-ecarts-restants.md](docs/audit/suivi-ecarts-restants.md).

Aucun lot de développement n'est ouvert : il reste les contrôles, l'exploitation et la mise en conformité de la documentation ci-dessous.

## Règles pour les lots

- **Fin de lot** : suite de tests complète verte, cases cochées, décisions notées sous le lot, puis un commit par lot (sans attribution Claude). Ne pas enchaîner sur le lot suivant avant ce commit.
- **Reprise** : un lot commencé non terminé se reprend à sa première case non cochée ; noter sous le lot ce qui est déjà fait et pourquoi on s'est arrêté.
- **Nommage** : dans le code, le rôle s'appelle `pourvoyeur` (jamais `client`, réservé au client de test Django). Les demandes utilisent `demandeur` / `destinataire`. Vocabulaire de l'interface : [docs/vocabulaire.md](docs/vocabulaire.md).
- **E-mails** : tout envoi passe par `amee/courrier.py::envoyer` (canal immédiat ou différé, voir [docs/deploy/cron.md](docs/deploy/cron.md)) ; un test de garde l'impose.
- **Vocabulaire** : le test `amee/test_vocabulaire.py` doit rester vert ; adapter ses listes quand un libellé change volontairement.
- **Pages** : `amee/test_pages_sans_erreur.py` balaie les pages ; toute nouvelle page y est couverte.

## À faire sur le serveur après les lots 18 à 24

- [ ] `python manage.py migrate` (groupe de gestion, profil privé, consentements), puis ouvrir la page « Groupe de gestion » pour vérifier les accès recopiés.
- [ ] `python manage.py seed_groupe_gestion --confirmer-production` si les quatre comptes de gestion n'existent pas encore (adresses dans `backoffice/seed_adresses.py`).
- [ ] Faire valider par le Bureau le texte de la case « règle du réseau » de l'inscription (`portals/forms.py`).
- [ ] Petit lot de nettoyage : retirer `donnees_acceptees_le` et les champs du règlement du roster, maintenant recopiés dans `Consentement` ; voir [cadrage](docs/conception/cadrage-modeles-identite.md).

## Reste des lots livrés

Contrôles et reprises notés à la fin des lots archivés, à faire quand l'occasion se présente (détail : [archive](docs/archive/lots-livres.md)).

- [ ] **Contrôles dans un navigateur** (les tests Django ne les couvrent pas) : rendu des écrans de candidature consultant, du tableau de bord des contenus, et ouverture du menu « Nouveau » sur téléphone ; comportement du JavaScript des formulaires ; revue sur un vrai téléphone (site public et espaces membre, consultant, pourvoyeur ; pas l'administration).
- [ ] **Performance, second temps** : requêtes du backoffice et des espaces connectés ; `width` et `height` sur toutes les cartes du site ; mesure en production (PageSpeed mobile) ; en-têtes Apache seulement si la mesure le justifie ; cache de pages seulement si les temps dépassent 300 ms (conception dans l'archive, lot 25).
- [ ] **Assistance** : un candidat à l'adhésion peut ouvrir des tickets sans limite ; plafonner le nombre de tickets ouverts par personne si des abus apparaissent (lot 14).
- [ ] **Vidéos** : simplifier le traitement des fichiers téléversés (le lien est le cas courant) ; voir la section « Vidéos » du suivi des écarts.

## À faire avant de remettre l'outil à l'équipe de prise en charge

- [ ] **Retirer le vocabulaire technique des textes que le Bureau lit** (noms de commandes, « tâche planifiée », « cron », chemins de documents). Le Bureau n'a pas à connaître ces mots ; la technique reste dans `docs/`. Textes à reprendre (fait pour la page Newsletter, dont un test garde l'absence de jargon) :
  - Paramètres du site : aide de « Envoi des e-mails » (« commande planifiée… ») et de « Durées de conservation » (`purger_donnees_anciennes`) dans `backoffice/organization_views.py` ; aide du champ « E-mails par passage » dans `web_public/models.py` ;
  - page « File d'envoi des e-mails » (`backoffice/templates/backoffice/courrier/file.html`) : nom de commande `envoyer_courrier_en_file` ;
  - tout nouveau texte écrit pour le Bureau : dire ce que la personne voit et fait, pas comment la machine s'y prend.
- [ ] Relire les libellés « Campagne », « édition », « lot », « passage » dans les pages et e-mails visibles du Bureau : préférer « envoi », « mise en avant », « nouveautés ».

## Mise en conformité de la documentation (adoption du squelette, 2026-12-10)

Adoption en niveau léger, par ajouts seulement : [CLAUDE.md](CLAUDE.md), [rules/CONVENTIONS.md](rules/CONVENTIONS.md), [docs/JOURNAL_DECISIONS.md](docs/JOURNAL_DECISIONS.md), [docs/JOURNAL_INCIDENTS.md](docs/JOURNAL_INCIDENTS.md) (4 fichiers ajoutés, aucun déplacé ni modifié). Ce qui suit est à faire plus tard, sans urgence ; le skill de rédaction (regles-docs) donne la marche.

- [ ] **Relire et confirmer** les paramètres déduits dans rules/CONVENTIONS.md (type de projet, criticité, langue du code, palier de supervision).
- [ ] **Marquer le régime** (profil et régime en en-tête) des documents existants de docs/ : le contrôle du skill les signale tous. Choisir pour chacun : vivant (mis à jour avec le code), opérationnel ou figé daté.
- [ ] Le contrôle du skill signale « <projet> » dans docs/deploy.md et docs/deploy/checklist.md : c'est un emplacement voulu (le dossier du projet sur le serveur), pas une erreur ; rien à corriger, seulement à savoir.
- [ ] Trois liens morts dans backoffice/management/README.md (`../../../docs/...` : un « ../ » de trop, il faut `../../docs/...`).
- [ ] Les fichiers ROADMAP, ARCHITECTURE et SECURITY du squelette ne sont pas créés : leur rôle est tenu par TODO.md, docs/conception/ et docs/deploy/ (correspondance dans CLAUDE.md). Le contrôle les signale absents, c'est voulu.
- [ ] **Écarts connus entre les conventions du modèle et le projet** (à trancher : appliquer ou écarter la règle) : identifiants entiers exposés dans les adresses (la convention dit UUID) ; pas de journaux en JSON ni de point /health ; travail direct sur la branche principale (la convention dit une branche par lot) ; une partie de la logique métier est encore dans les vues (cms_views, organization_views) ; le jargon technique reste à retirer des textes lus par le Bureau (section ci-dessus).
- [ ] Contrôle mécanique : `python scripts/verifier.py <racine> --creation` (dossier scripts/ du skill projet-squelette).
