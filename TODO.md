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

## Lot 27 — Système de composants des espaces connectés

Maquettes de Claude Design livrées le 2026-12-12 ; l'espace pourvoyeur est migré (ossature, tableau de bord, appels à mission et leur fiche, candidatures, annuaire, fiche consultant, mises en relation, invitations, missions, messagerie). Description : [charte-espaces-connectes.md](docs/charte-ui/charte-espaces-connectes.md), brief des maquettes : [brief-claude-design-profils.md](docs/charte-ui/brief-claude-design-profils.md).

- [ ] Contrôle visuel dans un navigateur (ordinateur et téléphone), écran par écran, par le responsable du produit ; retours à renvoyer à Claude Design.
- [x] Pourvoyeur : formulaire de création d'un appel, paramètres du profil, retours d'expérience (liste, formulaire, détail) migrés le 2026-12-12 (rendu des champs : `{% champ %}` et `{% resume_erreurs %}`, `theme/templatetags/ds_forms.py`).
- [x] Pourvoyeur : pagination à 25 lignes (`portals/listes.pagine`, `ui/_pagination.html`, tag `adresse_page`) sur appels, annuaire, invitations, missions, mises en relation et retours ; les autres espaces la reprendront.
- [x] **Espace pourvoyeur clos le 2026-12-12** (toutes les pages migrées, y compris « Consultants bloqués »). Restes hors maquette, à traiter avec l'espace consultant : la messagerie à deux volets est faite (gabarits partagés avec le consultant : à contrôler dans son espace), et deux gabarits sans route à supprimer avec le retrait des anciens composants (`pourvoyeurs/collaborations/collaborations.html` et sa vue `pourvoyeur_collaborations`, `pourvoyeurs/missions/proposer_mission.html`).
- [x] **Espace consultant migré le 2026-12-12** : ossature (menu par situation, surbrillance, pastilles), tableau de bord, appels à mission (liste, fiche, candidature en fenêtre), invitations, mises en relation, réseau, missions, Mon profil (visibilité, complétude, adhésion), modification du profil, dossier consultant, évaluations, expériences, adhésion, dossier d'adhésion du candidat, utilisateurs bloqués, assistance et signalements (pages partagées avec le pourvoyeur), messagerie à deux volets. La candidature au roster est migrée aussi (champs `{% champ %}`, listes à étiquettes restylées, lignes de langues et de certifications ; contrôlée dans Chrome : étapes, ajout de lignes, étiquettes).
- [x] **Gestion, premier temps (2026-12-12)** : ossature (menu par rôle avec groupes, surbrillance, pastilles, logo), tableau de bord, membres, pourvoyeurs, dossiers consultants (liste), appels et missions, demandes et signalements, incidents, sanctions, bureaux membres, messages reçus, assistance. Les pages non migrées s'affichent dans le nouveau cadre avec une couche de compatibilité (`.ds-compat`, fin de `espace.css`), lisibles mais à l'ancien style.
- [x] **Gestion, second temps (2026-12-12), retours du propriétaire** : fiches membre, pourvoyeur, dossier consultant, appel et mission, bureau membre (décisions en modales ; la décision du Conseil prend la date du jour et l'utilisateur connecté), mandats et fonctions du Bureau, paiements (cotisation avec recherche du membre, nouveau membre en assistant à 4 étapes, dépense, cotisation d'un bureau, champs facultatifs indiqués), groupe de gestion (personne recherchable), file d'e-mails. « Signalements » devient une page à part (groupe Qualité) ; « Tickets d'assistance » passe dans Contenus et communication ; les référentiels du roster sont accessibles depuis les paramètres du site.
- [ ] Gestion, pages restantes à migrer (la couche `.ds-compat` disparaît avec elles) : fiche incident, message reçu (détail), contenus et publications (tableau de bord, formulaires et fiches des articles, ressources, opportunités, vidéos, galeries, corbeille ; les onglets de langue sont déjà corrigés), newsletter, finance (transactions, détail, activation, audit, tableau de bord des paiements), paramètres du site et FAQ, référentiels du roster, tickets d'assistance (détail).
- [ ] Retirer les anciens composants `amee-*` et les styles du tableau de bord pourvoyeur devenus inutiles une fois les trois espaces migrés.
- [x] Carré « A » provisoire remplacé par le logo officiel (`web_public/img/logo-amee.png`) dans les espaces pourvoyeur et consultant ; à reprendre dans la gestion. Avatar de secours : une photo introuvable affiche les initiales (`avatar_secours.js`).

## À faire sur le serveur après les lots 18 à 24

- [ ] `python manage.py migrate` (groupe de gestion, profil privé, consentements), puis ouvrir la page « Groupe de gestion » pour vérifier les accès recopiés.
- [ ] `python manage.py seed_groupe_gestion --confirmer-production` si les quatre comptes de gestion n'existent pas encore (adresses dans `backoffice/seed_adresses.py`).
- [ ] Faire valider par le Bureau le texte de la case « règle du réseau » de l'inscription (`portals/forms.py`).
- [x] Nettoyage des anciens champs de consentement (fait le 2026-12-12) : `User.donnees_acceptees_le` et `ConsultantProfile.reglement_*` sont supprimés ; la table `Consentement` est la seule source, lue par des propriétés de même nom (`user.donnees_acceptees_le`, `profil.reglement_accepte_le`, `profil.reglement_version_acceptee`) et écrite par `profil.accepter_reglement(version)` et `creer_compte_inactif`. Migrations accounts 0013 et roster 0025 (recopie finale sans doublon avant retrait).

## Reste des lots livrés

Contrôles et reprises notés à la fin des lots archivés, à faire quand l'occasion se présente (détail : [archive](docs/archive/lots-livres.md)).

- [ ] **Contrôles dans un navigateur** (les tests Django ne les couvrent pas) : rendu des écrans de candidature consultant, du tableau de bord des contenus, et ouverture du menu « Nouveau » sur téléphone ; comportement du JavaScript des formulaires ; revue sur un vrai téléphone (site public et espaces membre, consultant, pourvoyeur ; pas l'administration).
- [ ] **Performance, second temps** : requêtes du backoffice et des espaces connectés ; `width` et `height` sur toutes les cartes du site ; mesure en production (PageSpeed mobile) ; en-têtes Apache seulement si la mesure le justifie ; cache de pages seulement si les temps dépassent 300 ms (conception dans l'archive, lot 25).
- [ ] **Assistance** : un candidat à l'adhésion peut ouvrir des tickets sans limite ; plafonner le nombre de tickets ouverts par personne si des abus apparaissent (lot 14).
- [ ] **Vidéos** : simplifier le traitement des fichiers téléversés (le lien est le cas courant) ; voir la section « Vidéos » du suivi des écarts.

## À faire avant de remettre l'outil à l'équipe de prise en charge

- [x] **Retirer le vocabulaire technique des textes que le Bureau lit** (fait le 2026-12-12) : paramètres du site (envoi des e-mails, durées de conservation), file d'e-mails, messages de la newsletter ; un test garde l'absence de ces mots sur les pages « File d'e-mails » et « Paramètres du site ». Tout nouveau texte pour le Bureau dit ce que la personne voit et fait, pas comment la machine s'y prend.
- [x] Libellés « Campagne », « édition », « lot », « passage » relus dans les pages et messages du Bureau : « passage » et « lot » retirés des textes visibles (restent seulement dans le code et les commentaires).

## Mise en conformité de la documentation (adoption du squelette, 2026-12-10)

Adoption en niveau léger, par ajouts seulement : [CLAUDE.md](CLAUDE.md), [rules/CONVENTIONS.md](rules/CONVENTIONS.md), [docs/JOURNAL_DECISIONS.md](docs/JOURNAL_DECISIONS.md), [docs/JOURNAL_INCIDENTS.md](docs/JOURNAL_INCIDENTS.md) (4 fichiers ajoutés, aucun déplacé ni modifié). Ce qui suit est à faire plus tard, sans urgence ; le skill de rédaction (regles-docs) donne la marche.

- [ ] **Relire et confirmer** les paramètres déduits dans rules/CONVENTIONS.md (type de projet, criticité, langue du code, palier de supervision).
- [ ] **Marquer le régime** (profil et régime en en-tête) des documents existants de docs/ : le contrôle du skill les signale tous. Choisir pour chacun : vivant (mis à jour avec le code), opérationnel ou figé daté.
- [ ] Le contrôle du skill signale « <projet> » dans docs/deploy.md et docs/deploy/checklist.md : c'est un emplacement voulu (le dossier du projet sur le serveur), pas une erreur ; rien à corriger, seulement à savoir.
- [ ] Trois liens morts dans backoffice/management/README.md (`../../../docs/...` : un « ../ » de trop, il faut `../../docs/...`).
- [ ] Les fichiers ROADMAP, ARCHITECTURE et SECURITY du squelette ne sont pas créés : leur rôle est tenu par TODO.md, docs/conception/ et docs/deploy/ (correspondance dans CLAUDE.md). Le contrôle les signale absents, c'est voulu.
- [ ] **Écarts connus entre les conventions du modèle et le projet** (à trancher : appliquer ou écarter la règle) : identifiants entiers exposés dans les adresses (la convention dit UUID) ; pas de journaux en JSON ni de point /health ; travail direct sur la branche principale (la convention dit une branche par lot) ; une partie de la logique métier est encore dans les vues (cms_views, organization_views) ; le jargon technique reste à retirer des textes lus par le Bureau (section ci-dessus).
- [ ] Contrôle mécanique : `python scripts/verifier.py <racine> --creation` (dossier scripts/ du skill projet-squelette).
