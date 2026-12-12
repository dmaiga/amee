# TODO

Reste à faire. Les lots terminés (13 à 17, 20, 25, 26, et les lots 1 à 12 avant eux) sont archivés dans [docs/archive/lots-livres.md](docs/archive/lots-livres.md) ; leur détail est aussi dans l'historique git. Ce qui reste d'exploitation sur le serveur (tâches planifiées, réglages, validations) est dans [docs/audit/suivi-ecarts-restants.md](docs/audit/suivi-ecarts-restants.md).

Les lots ouverts viennent de la revue UX du 2026-12-08 : chacun s'appuie sur un document de [docs/conception/](docs/conception/README.md), à lire avant de commencer le lot, car c'est lui qui porte les décisions.

## Règles pour les lots

- **Fin de lot** : suite de tests complète verte, cases cochées, décisions notées sous le lot, puis un commit par lot (sans attribution Claude). Ne pas enchaîner sur le lot suivant avant ce commit.
- **Reprise** : un lot commencé non terminé se reprend à sa première case non cochée ; noter sous le lot ce qui est déjà fait et pourquoi on s'est arrêté.
- **Nommage** : dans le code, le rôle s'appelle `pourvoyeur` (jamais `client`, réservé au client de test Django). Les demandes utilisent `demandeur` / `destinataire`. Vocabulaire de l'interface : [docs/vocabulaire.md](docs/vocabulaire.md).
- **E-mails** : tout envoi passe par `amee/courrier.py::envoyer` (canal immédiat ou différé, voir [docs/deploy/cron.md](docs/deploy/cron.md)) ; un test de garde l'impose.
- **Vocabulaire** : le test `amee/test_vocabulaire.py` doit rester vert ; adapter ses listes quand un libellé change volontairement.
- **Pages** : `amee/test_pages_sans_erreur.py` balaie les pages ; toute nouvelle page y est couverte.

## Ordre conseillé

Aucune urgence : le site public et le CMS (seuls utilisés pour l'instant) sont livrés. Les lots ci-dessous concernent les espaces membre, consultant et pourvoyeur, pas encore sollicités.

```
18 Navigation du pourvoyeur ──┬─ 19 Messagerie : démarrer depuis la personne
21 Groupe de gestion ─────────┤
23 Cadrage des modèles (étude) ─ avant 22 pour la partie identité ── 22 Profil privé
24 Reversement documentaire ── en dernier
```

Ordre restant conseillé : **19, 21, 23, 22, 24**. Le lot 18 est livré ci-dessous.

## Lot 18 — Navigation du pourvoyeur

Conception : [navigation-pourvoyeur.md](docs/conception/navigation-pourvoyeur.md). Dépend de 13.

- [x] Menu en blocs : Besoin, Suivi, Échanges, Aide, avec pastilles.
- [x] Éclater « Missions et invitations » : Invitations, Missions ; candidatures dans la fiche de l'appel à mission.
- [x] « Trouver un consultant » : onglets Annuaire et Mes mises en relation.
- [x] Action « Inviter » depuis la fiche d'un appel et d'un consultant.
- [x] Libellés et statuts en français courant (plus de « EN ATTENTE », « SANS SUITE »).
- [x] Tableau de bord orienté actions.
- [x] Compte restreint : toutes les entrées visibles, boutons d'action désactivés avec la raison.
- [x] Test de vocabulaire : « collaboration » et « demande de contact » absents de l'écran.

Décisions de livraison (2026-12-11) : l’ancienne URL de suivi redirige vers Invitations, Missions, Mes mises en relation ou la fiche de l’appel selon ses filtres. Les réponses aux invitations sont signalées par les notifications non lues ; les candidatures récentes gardent une fenêtre de 24 h. Les actions d’un compte restreint sont désactivées dans l’interface et refusées côté serveur. Les candidatures restent sur la fiche de chaque appel.

Vérification : suite complète PostgreSQL, compilation des gabarits, contrôle de vocabulaire, compilation du CSS.

## Lot 19 — Messagerie : démarrer depuis la personne

Conception : [messagerie.md](docs/conception/messagerie.md). Dépend de 14 et 18.

- [x] Bouton « Écrire » (ou « Demander une mise en relation ») sur fiche consultant, annuaire, réseau, mises en relation, fiche d'appel, invitation, mission.
- [x] Bouton « Nouveau message » dans la messagerie, avec recherche parmi toutes les relations acceptées.
- [x] Une candidature reçue vaut accord de contact pour cet appel.
- [x] Conversations en lecture seule avec la raison affichée (privé, bloqué, restreint).
- [x] État vide avec les liens utiles.
- [x] Pas d'indicateur « en ligne » ni « vu à ».

Décisions de livraison (2026-12-11) : le bouton « Écrire » est un composant unique (`{% bouton_ecrire personne %}`, messagerie/templatetags) : il affiche « Écrire » si l'échange est permis, « Demander une mise en relation » quand un lien de demande est fourni (fiche du consultant), un bouton désactivé avec la raison si le compte est restreint, et rien sinon. Placé sur la fiche et l'annuaire du pourvoyeur, Mes mises en relation, Invitations, Missions, candidatures de l'appel, réseau du consultant, accès accordés, invitation et mission côté consultant. Une candidature reçue ou une mission confirmée ou terminée vaut accord de contact (la relation se calcule, rien n'est stocké). « Nouveau message » propose toutes les relations avec recherche. Raison affichée en lecture seule : compte restreint, compte inactif, relation retirée ; la raison « profil privé » viendra avec le lot 22, et une personne bloquée reste masquée comme avant.

## Lot 21 — Groupe de gestion

Conception : [identite-visibilite-acces.md](docs/conception/identite-visibilite-acces.md). Dépend de 13. Migration de données.

- [x] Accès de gestion séparé de `role` et du mandat du Bureau ; `acces_gestion(user)` en dépend.
- [x] Trois rôles de gestion (SUPERADMIN, BUREAU, COMPTA) avec description courte affichée.
- [x] Un SUPERADMIN du groupe ajoute ou change le rôle des autres ; chaque changement est journalisé.
- [x] Migration des comptes de gestion actuels.
- [x] Commande `seed_groupe_gestion` créant les quatre personnes (un SUPERADMIN, deux BUREAU, un COMPTA) ; adresses dans le seed seulement, mot de passe jamais en dur.
  - **À respecter** : les adresses des membres du Bureau actuellement dans les seeds ne sont pas leurs vraies adresses (voir lot 24). Ce seed lit les adresses depuis **une seule constante partagée** avec `seed_members_be` et `seed_board_membership`, pour que le remplacement du lot 24 se fasse en un seul endroit. Les seeds retrouvent les personnes par leur adresse : un changement d'adresse doit rester cohérent entre les trois.
- [x] Mettre à jour `backoffice/management/README.md`.
- [x] Tests : une personne du groupe garde son espace consultant ; un consultant ordinaire ne voit jamais la gestion.

Décisions de livraison (2026-12-11) : l'accès de gestion est la table `accounts.AccesGestion` (une ligne par personne, rôle SUPERADMIN, BUREAU ou COMPTA, `actif`) ; `amee.access.role_gestion(user)` en est l'unique source (un superutilisateur système vaut SUPERADMIN). Le siège au Bureau ne donne plus l'accès à la gestion : la migration 0010 a accordé BUREAU aux membres du mandat en cours et recopié les rôles existants, sans toucher à `User.role`. Passerelle : un compte créé avec le rôle SUPERADMIN, BUREAU ou COMPTA reçoit sa ligne automatiquement (`createsuperuser`, seeds) ; un accès retiré (`actif=False`) n'est jamais recréé. Page « Groupe de gestion » réservée au SUPERADMIN : ajout par adresse d'un compte existant, changement de rôle, retrait, rétablissement, trace dans l'audit (domaine « Groupe de gestion ») ; on ne modifie pas son propre accès ni le dernier SUPERADMIN. L'assistance du Bureau (`tickets.membres_bureau`) suit le groupe. Le seed `seed_groupe_gestion` lit `backoffice/seed_adresses.py`, constante désormais partagée avec `seed_members_be` et `seed_board_membership` (lot 24 : un seul endroit à changer). Attribution confirmée le 2026-12-12 : un SUPERADMIN, deux BUREAU, un COMPTA, avec leurs vraies adresses (dans `seed_adresses.py`, hors liste du Bureau). **Sur le serveur** : lancer `migrate`, puis vérifier la page Groupe de gestion.


## Lot 22 — Profil privé et visibilité

Conception : [identite-visibilite-acces.md](docs/conception/identite-visibilite-acces.md). Dépend de 14 et du cadrage 23. Migration de données.

- [x] Réglage unique visible / privé, consentement horodaté à l'inscription (texte de la règle du réseau à valider).
- [x] Comptes existants : visibles par défaut, sans nouveau consentement.
- [x] Profil privé exclu de l'annuaire, du roster, des recherches et des invitations ; un consultant privé ne peut recevoir ni invitation ni mission.
- [x] Le pourvoyeur ne voit que des consultants visibles, jamais les membres.
- [x] Registre (contacts acceptés + conversations ouvertes) : seul le registre peut écrire à un profil privé.
- [x] Message permanent sur le tableau de bord, avec « Rendre mon profil visible ».
- [x] Le Bureau voit les profils privés, avec trace de chaque consultation dans l'audit.
- [x] Remplace `publication_publique` : migration et nettoyage des usages.
- [x] Tests d'opacité sur chaque liste de personnes (à ne pas régresser).

Décisions de livraison (2026-12-12) : `User.profil_prive` (faux pour tous les comptes existants) et `User.consentement_reseau_le` ; table `accounts.Consentement` (type, version, date) recopiée depuis `donnees_acceptees_le`, le règlement du roster et l'ancienne acceptation de publication (migration accounts 0012). `publication_publique` et `publication_acceptee_le` sont supprimés. `donnees_acceptees_le` et les champs du règlement restent en place (encore lus par l'inscription et le roster) : à retirer dans un lot de nettoyage. `ConsultantProfile.visibles()` = profils publiés non privés, utilisé par l'annuaire du pourvoyeur, le réseau des consultants, la demande de mise en relation et l'accès aux photos. Un consultant visible est nommé aux pourvoyeurs (plus de pseudonyme) ; `id_consultant` n'est plus qu'une référence interne. Registre : un pourvoyeur déjà en relation garde la fiche d'un consultant devenu privé (coordonnées partagées) mais ne le voit plus dans l'annuaire ; la messagerie reste ouverte avec les relations existantes. Un profil privé ne reçoit ni nouvelle demande de mise en relation, ni notification d'appel public, ni invitation, sauf s'il a lui-même postulé à l'appel. L'inscription d'un membre exige l'acceptation de la règle du réseau (texte à faire valider par le Bureau). Le message permanent et le bouton « Rendre mon profil visible » sont sur l'accueil membre, avec « Passer en profil privé » quand le profil est visible. Le Bureau voit les profils privés ; chaque ouverture d'une fiche privée laisse une trace d'audit (domaine Roster, action `consultation_profil_prive`). **À valider par le Bureau** : le texte de la case « règle du réseau » à l'inscription (portals/forms.py). **Sur le serveur** : `migrate` ; aucun compte ne change de visibilité.


## Lot 23 — Cadrage des modèles d'identité (étude avant code)

Conception : [identite-visibilite-acces.md](docs/conception/identite-visibilite-acces.md). À faire avant la partie identité du lot 22.

- [x] Inventaire des champs de `User`, `Membership` et `ConsultantProfile` : doublons, lieu de l'identité de base, champs à masquer.
- [x] Proposition de répartition cible et de migration, validée par toi avant tout code.
- [x] Résultat noté sous le lot ; éventuellement de nouveaux lots issus de l'étude.

Résultat (2026-12-12) : étude dans [cadrage-modeles-identite.md](docs/conception/cadrage-modeles-identite.md). Neuf doublons ou ambiguïtés relevés, dont un défaut (cinq gabarits du pourvoyeur lisent `membership.photo`, champ inexistant) et un écart important : `publication_publique` veut dire « montrer mon nom » alors que le lot 22 le remplace par « privé = absent de l'annuaire ». Répartition proposée : visibilité et consentement réseau sur `User`, adhésion en instantané, profil consultant, table `Consentement`, pas de fusion des diplômes ni des CV. Proposition validée le 2026-12-12 (les cinq points tranchés : oui). Les correctifs sans risque ont été faits : photos des candidats, nom au lieu de `username`.

## Lot 24 — Reversement documentaire

Dernier lot, une fois les autres livrés.

- [ ] Mettre à jour [membre-consultant](docs/parcours/membre-consultant.md), [bureau-et-roles](docs/parcours/bureau-et-roles.md) et [pourvoyeur-client](docs/parcours/pourvoyeur-client.md) d'après les décisions.
- [ ] Reverser les composants et règles de formulaires dans la [charte des espaces connectés](docs/charte-ui/charte-espaces-connectes.md).
- [ ] Mettre à jour [docs/vocabulaire.md](docs/vocabulaire.md) (Invitations, Missions, Mes mises en relation).
- [ ] Marquer les documents de `docs/conception/` « livré » ou les retirer.
- [x] **Adresses e-mail des seeds** (revu le 2026-12-10, décision) : **ne pas remplacer les adresses dans les seeds**. Les seeds ne servent qu'aux tests locaux ; les vrais membres ont leurs propres comptes (importés de l'ancienne base ou créés par inscription), et quelqu'un qui a oublié son mot de passe le réinitialise par « Mot de passe oublié ». Remplacer les adresses n'aurait presque aucun effet et risquerait de créer des doublons. À la place, **précautions** (faites) : `seed_members_be` exige `--confirmer-production` hors développement ; `rapport_base` signale les comptes restés en `@amee.com` (domaine qui n'est pas le nôtre : un e-mail y partirait chez un inconnu) ; checklist, attentions et README mis à jour. **À vérifier sur le serveur** : `python manage.py rapport_base` ; s'il signale des comptes en `@amee.com`, corriger leur adresse dans le backoffice ou les désactiver.
  - Concerne `seed_members_be.py`, `seed_board_membership.py`, le seed du groupe de gestion (lot 21) et `amee/test_securite.py`.
  - Préférer **une constante unique** importée par les trois seeds, plutôt que trois listes à tenir à jour.
  - Les comptes déjà créés en base avec les anciennes adresses doivent être **mis à jour, pas recréés** : les seeds retrouvent les personnes par adresse, et un seed relancé avec de nouvelles adresses créerait des doublons sans lien avec leurs adhésions, cotisations et fonctions du Bureau. Prévoir une commande ou une étape de reprise avec simulation par défaut (comme `reprise_donnees_importees`), puis `rapport_base` pour vérifier.
  - Aucun e-mail ne doit partir à cette occasion (changement d'adresse sans notification).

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
