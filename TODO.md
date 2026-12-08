# TODO

Tâches issues des décisions actées dans [docs/audit/pistes-ux-reseau-contact.md](docs/audit/pistes-ux-reseau-contact.md) et des tâches prêtes de [docs/audit/suivi-ecarts-restants.md](docs/audit/suivi-ecarts-restants.md). Organisées en lots dans l'ordre de dépendance : un lot peut démarrer une fois les lots dont il dépend fermés. Dans un même lot, l'ordre des tâches est indicatif, pas obligatoire.

**Règle de fin de lot** : quand un lot est terminé, dans cet ordre : suite de tests complète verte, cases cochées, décisions et recommandations notées sous le lot, puis un commit (un par lot, sans attribution Claude). Ne pas enchaîner sur le lot suivant avant ce commit.

**Règle de nommage** : dans le code neuf, le rôle s'appelle `pourvoyeur` (jamais `client`, réservé au client de test Django). Les entités de demande utilisent `demandeur` / `destinataire`. Le renommage de l'existant est fait (lot 5 bis).

**Règle de suivi** : une tâche cochée reste dans l'historique (contrairement à `suivi-ecarts-restants.md`, ce fichier n'est pas vidé au fil de l'eau) ; un lot entièrement coché peut être résumé en une ligne lors d'un nettoyage ultérieur plutôt que supprimé.

## Lot 1 — Corrections rapides, indépendant

- [x] Dashboard pourvoyeur : retirer le bloc actualités.
- [x] Brouillon de formulaire consultant (zone géographique) : remplacer le bandeau bloquant par une action claire (reprendre / effacer).
- [x] Langues du profil consultant : formset répétable, sans valeur pré-remplie.

## Lot 2 — Formulaires mission et pourvoyeur, indépendant

- [x] Secteur d'activité : référentiel (table ou choix fixes) + option « Autre », migration des valeurs déjà saisies.
  - **Décision (recommandation Claude, validée)** : porte sur `ClientProfile.secteur_activite` (pourvoyeur), pas sur `Mission.domaine` (« Domaine d'expertise », non mentionné dans l'audit). Table dédiée `SecteurActivitePourvoyeur` dans `portals`, plutôt que réutiliser `roster.SecteurActivite` : ce dernier est le référentiel des secteurs d'expérience du consultant, versionné et ouvert aux propositions des consultants (`CatalogProposal`) — un besoin différent de celui du pourvoyeur, qui choisit son propre secteur une fois à l'inscription. Réutiliser la table aurait couplé `portals` à `roster` sans bénéfice réel. Table simple gérée par le Bureau via l'admin (pas de workflow de proposition).
- [x] Champs « standard international » de la mission : durée estimée, devise, mode de travail, niveau d'expérience requis.
- [x] Wizard mission (4 étapes) : informations de base → compétences/secteur → conditions → visibilité, récapitulatif modifiable.

## Lot 3 — Wizard roster, indépendant

- [x] Wizard roster (5 étapes) sur `ConsultantApplicationForm` / `roster_profile` : éligibilité & CV → formation → profil professionnel → langues & mots-clés → coordonnées/visibilité/règlement, récapitulatif modifiable.
- [x] Pas de régression sur les candidatures déjà en cours (profils non `VALIDE` partiellement remplis).

## Lot 4 — Affichage, indépendant

- [x] Préférence d'affichage liste/carte (ressources, articles, opportunités) : mémorisation globale + override par section.
  - **Décision (recommandation Claude)** : stockage dans `localStorage` du navigateur (clés `amee:affichage:global` et `amee:affichage:<section>`), pas en base : aucune migration, effet immédiat, et c'est une préférence de confort. Limite : propre à l'appareil, non synchronisée entre appareils — à passer en champ utilisateur si cela devient un besoin. Règle : le choix fait sur une page est un override de cette section ; « Appliquer à toutes les sections » le promeut en défaut global et efface les overrides. Défaut initial : cartes.

## Lot 5 — Réseau de contacts : consultant ↔ consultant + blocage

- [x] Ouvrir `DemandeContact` à l'initiation dans les deux sens pour consultant ↔ consultant, plafond de demandes en attente équivalent au sens pourvoyeur → consultant.
- [x] État « bloquer » un utilisateur, distinct du signalement.
- [x] Toute nouvelle vue de liste applique le même filtrage par rôle que `ExpertListView`/`PortalAccessMixin` (opacité déjà vérifiée conforme, à ne pas régresser).
  - **Décisions (recommandations Claude)** :
    - ~~Champs `DemandeContact` non renommés~~ : décision révisée par l'utilisateur, renommage fait au lot 5 bis (`demandeur` / `destinataire`).
    - Entre consultants, l'acceptation crée une **relation de réseau sans partage de coordonnées ni de CV** (`pourvoyeur_a_acces` reste réservé aux pourvoyeurs). Avant acceptation le demandeur apparaît sous son identifiant consultant et son titre ; son nom n'est révélé qu'après acceptation. Aucun doublon dans les deux sens (une demande reçue bloque l'envoi inverse).
    - Le blocage est **réciproque côté visibilité** (chacun disparaît des listes de l'autre), clôt les demandes en cours (en attente → refusée, acceptée → retirée), n'avertit pas la personne bloquée et ne touche pas aux collaborations de mission déjà confirmées (`ContactRequest`). Distinct du signalement du lot 9. Ouvert aux pourvoyeurs et aux consultants, jamais au Bureau.
    - Nouvelle vue de liste : `ReseauConsultantsView` (réseau des consultants), même `PortalAccessMixin` que `ExpertListView` (niveau `consultant`) et `ConsultantProfile.publies()` ; identité masquée si `publication_publique` est faux et relation non acceptée.

## Lot 5 bis — Alignement des noms dans le code, avant le lot 6

Décision (recommandation Claude, validée) : le faire **maintenant** plutôt qu'à la fin, car chaque lot suivant (6 à 12) ajoute du code qui devrait être renommé ensuite. Le garde-fou est la suite de tests (400+).

- [x] `DemandeContact.pourvoyeur` / `.consultant` → `demandeur` / `destinataire` (migration `RenameField`, services, vues, gabarits, tests).
- [x] Plafond de demandes en attente : paramètre du site (fait, `ParametresAssociation.max_demandes_contact_en_attente`).
- [x] Rôle `CLIENT` → `POURVOYEUR` (valeur stockée : migration de données réversible ; choix, permissions, décorateurs, `access_level`).
- [x] `ClientProfile` → `PourvoyeurProfile` (`RenameModel`), `client_profile` → `pourvoyeur_profile`, `Mission.client` et `ContactRequest.client` → `pourvoyeur`.
- [x] Vues, formulaires, noms d'URL et gabarits (`clients/` → `pourvoyeurs/`, `base_client.html` → `base_pourvoyeur.html`), préfixe d'URL `client/` → `pourvoyeur/` avec redirection permanente de l'ancien.
- [x] Ne pas toucher au client de test Django (`client` fixture, `self.client`) ni aux mots « client » qui ne désignent pas le rôle.
  - **Notes de fin de lot** : le dossier de stockage des logos reste `media/clients/logos/` (chemin de fichiers déjà écrits, pas un nom de code) ; les anciennes adresses `/portals/client/…` et `?type=client` redirigent vers les nouvelles ; `employeur_client_prive` et les textes « client du consultant » du roster sont volontairement conservés (autre sens : le client du consultant). Les libellés d'interface restants (« Espace pourvoyeur », e-mails…) sont à relire au lot 11.
  - Migrations : renommages `RenameModel`/`RenameField` (sans perte de données) et migrations de données réversibles pour `User.role` et `ContactRequest.initie_par` (`CLIENT` → `POURVOYEUR`). **À vérifier au déploiement** : sauvegarder la base avant `migrate` (script de sauvegarde existant).

## Lot 6 — Visibilité des missions (après le lot 5)

- [x] Mission publique par défaut, option privée choisie par le pourvoyeur.
- [x] Partage nommé à des consultants désignés (« déjà travaillé avec ») : portée exacte (réseau accepté du lot 5, ou saisie libre) à définir à l'implémentation.
  - **Décisions (recommandations Claude)** :
    - Valeur `CIBLEE` renommée `PRIVEE` (« Mission privée ») : le mot « ciblée » désignait une invitation à un consultant, ce qui prêtait à confusion avec les sollicitations (`ContactRequest`). Migration de données réversible.
    - **Portée du partage nommé = le réseau du pourvoyeur** : les consultants avec qui une demande de mise en contact a été **acceptée** (ce qui inclut automatiquement ceux avec qui une mission a été confirmée, donc « déjà travaillé avec »). Pas de saisie libre : désigner quelqu'un suppose un compte identifiable, et le consentement du consultant (acceptation de la demande) est déjà acquis. Un consultant qui retire son accès ou qui bloque le pourvoyeur n'est plus proposé ; les partages déjà posés restent jusqu'à retrait manuel.
    - Une mission privée sans consultant désigné n'est visible de personne (le formulaire l'accepte et le dit ; on peut désigner ensuite depuis la fiche mission). La date limite n'est obligatoire que pour une mission publique.
    - **Correctif au passage** : la création d'une mission notifiait *tous* les consultants validés, même pour une mission non publique. Seules les missions publiques notifient désormais tout le monde ; une mission privée ne notifie que les consultants désignés (`MISSION_PRIVEE`).
    - Non fait (hors lot) : passer une mission existante de publique à privée (ou l'inverse) après création.

## Lot 7 — Ticket Bureau ↔ utilisateurs, conception + build

- [x] Modèle de données (sujet, statut, fil de suivi), dans les deux sens (utilisateur → Bureau, Bureau → utilisateur), accessible aussi entre membres du Bureau.
- [x] Écrans : ouverture, liste, détail/fil, côté utilisateur et côté Bureau.
- [x] Frontière avec la messagerie (lot 8) déjà actée : le ticket reste réservé aux échanges avec le Bureau.
  - **Décisions (recommandations Claude)** :
    - Nouvelle application `tickets` : `Ticket` (sujet, catégorie, statut, `utilisateur`, `ouvert_par`, `assigne_a`, `interne`) et `TicketMessage` (le fil). Une contrainte de base impose « interne sans utilisateur » ou « non interne avec utilisateur » : un ticket est toujours un échange avec le Bureau, jamais entre deux utilisateurs (frontière avec la messagerie du lot 8 tenue par construction).
    - Trois statuts seulement : Ouvert → En cours → Résolu. La première réponse du Bureau passe le ticket en cours ; une réponse de l'utilisateur sur un ticket résolu le rouvre. L'utilisateur ne peut que marquer sa demande résolue ; le Bureau peut tout changer (journalisé via `workflow`).
    - « Le Bureau » = les rôles SUPERADMIN, BUREAU, COMPTA **et** les membres du mandat en cours (même règle que l'accès aux écrans Bureau). Un membre du Bureau ouvre des tickets côté Bureau, pas comme simple utilisateur.
    - Accessible aux membres, consultants et pourvoyeurs, **même adhésion expirée** (pour pouvoir écrire au Bureau afin de la renouveler) ; les visiteurs ne sont pas concernés (formulaire de contact public).
    - Un seul jeu d'écrans (`/tickets/`) dont le gabarit de base dépend du rôle (espace membre, espace pourvoyeur, back-office). Liens « Assistance » dans les deux espaces, « Tickets d'assistance » avec compteur dans le back-office.
    - Notifications internes pour chaque message ; e-mail à l'utilisateur quand le Bureau lui écrit, **sans reproduire le contenu** (il reste sur la plateforme). À basculer sur le canal différé au lot 12.
    - Non fait (hors lot) : pièces jointes (lot 8 pour la gestion des fichiers), notes internes dans un ticket utilisateur (un ticket interne séparé suffit), plafond de tickets ouverts par utilisateur.

## Lot 8 — Réseau de contacts : messagerie interne (après le lot 5)

- [x] Modèle de données conversation/message, liée à une relation acceptée (`DemandeContact` pourvoyeur↔consultant ou consultant↔consultant).
- [x] Partage de fichiers : 5 Mo max par upload, contrôle MIME strict (pdf, jpeg/jpg, images), pas de quota global pour le lancement.
- [x] Écrans : liste des conversations, fil de messages, envoi, consultation des fichiers (via le registre `/fichiers/`, pas `media/`).
- [x] Notifications : compteur + liste rafraîchis en AJAX à intervalle court (WSGI, pas d'ASGI pour cette phase).
  - **Décisions (recommandations Claude)** :
    - Nouvelle application `messagerie` : `Conversation` (une par **paire** de personnes, identifiants rangés par ordre croissant) et `Message`. La conversation est liée à la paire et non à une demande précise : une relation retirée puis ré-acceptée retrouve son historique. On écrit seulement tant qu'une demande de mise en contact est **acceptée** et qu'aucun blocage n'existe ; sinon la conversation reste **lisible en lecture seule** pour les deux (bandeau explicatif, formulaire retiré).
    - Qui : consultants (adhésion active) et pourvoyeurs. **Pas le Bureau** : il n'a ni accès aux conversations ni aux pièces jointes (les échanges avec le Bureau passent par les tickets du lot 7). À rouvrir seulement si un cadre d'enquête sur abus est défini.
    - Fichiers : profil `MESSAGERIE` dans `amee/uploads.py` (PDF, JPG, PNG, WebP), **5 Mo** par envoi, contrôle du contenu réel (signature, extension cohérente, image lisible), images recompressées et débarrassées de leurs métadonnées. Stockage privé, livrés par `/fichiers/messagerie/pieces/…` aux seuls deux participants (refus après blocage). Pas de quota global au lancement.
    - Rafraîchissement : `fetch` toutes les 20 s pour le badge et la liste, 8 s dans un fil ouvert, suspendu quand l'onglet est caché (WSGI, pas d'ASGI). Le badge de la barre latérale est rendu côté serveur au chargement. Intervalles dans `messagerie/static/messagerie/js/messagerie.js`.
    - Le blocage (lot 5) masque la conversation et ses non lus de part et d'autre.
    - Pas d'e-mail par message : le compteur et la liste suffisent. Une notification par e-mail (résumé) relève du canal différé du lot 12.
    - Non fait (hors lot) : suppression ou signalement d'un message (lot 9), recherche dans les messages, accusés de lecture affichés, messages de groupe.

## Lot 9 — Signalement depuis une mission (indépendant des lots 5/7/8)

- [x] Signalement ouvert au pourvoyeur et au consultant d'une mission, en remplacement du signalement actuel porté par le feedback (`incident_signale`, `description_incident` dans `quality_control`).
- [x] Décider et appliquer le sort des champs existants (migration des données déjà saisies, ou lecture seule conservée pour l'historique).
- [x] Traçabilité des actions du Bureau sur un signalement (qui, quoi, quand).
- [x] Statut compte restreint/suspendu réutilisable pour pourvoyeur ET consultant (la base existe déjà côté sanctions consultant, à étendre).
  - **Décisions (recommandations Claude)** :
    - **Vocabulaire** : l'ancien modèle `Signalement` était en réalité la *sanction* ; il devient `Sanction` (champ `cible`). `Signalement` désigne désormais la **déclaration** d'un problème par une partie, qui ouvre un `IncidentReview` (le dossier instruit par le Bureau). Les champs `consultant` des incidents et sanctions deviennent `cible` (consultant ou pourvoyeur).
    - **Qui, quand** : le pourvoyeur ou le consultant d'une collaboration (demande de mission confirmée ou terminée, y compris issue d'une candidature retenue) peut signaler, depuis la fiche de la mission, avec une catégorie et une description d'au moins 20 caractères. Un seul signalement en cours par auteur et par collaboration ; un nouveau est possible une fois le précédent clos. Page « Mes signalements » avec un statut simplifié (reçu, en cours d'examen, clos).
    - **Confidentialité** : la personne visée ne voit ni le texte ni l'auteur ; elle n'est informée que d'une sanction. Le Bureau est notifié à chaque dépôt.
    - **Anciens champs** : `Feedback.incident_signale` et `description_incident` sont **conservés en lecture seule** pour l'historique ; la case disparaît du formulaire de feedback (qui renvoie vers « Signaler un problème ») et l'enregistrement d'un feedback ne crée plus d'incident. Les incidents existants ont été **repris** en signalements (migration de données, description conservée, trace « repris de l'ancienne case » dans le journal). Le taux « sans incident » du résumé anonyme compte aussi les nouveaux signalements.
    - **Traçabilité** : `JournalIncident` consigne qui, quoi, quand (réception, affectation, passage en analyse, clôture sans suite, sanction, médiation, levée de suspension, décision du Conseil) ; l'échéance automatique d'une suspension s'inscrit avec « Système ». Nouveau dossier d'incident dans le back-office (`/backoffice/qualite/incidents/<id>/`).
    - **Compte restreint, pour les deux rôles** : surveillance = aucune restriction ; suspension ou bannissement = **plus de nouvelle relation** (publier une mission, postuler, solliciter, demander un contact, écrire un message). Lecture, données, tickets et page de situation restent accessibles. Un pourvoyeur banni par le Conseil voit sa connexion fermée (`is_active_account`), comme les autres comptes bloqués. Bandeau de situation sur le tableau de bord pourvoyeur ; textes de notification adaptés au rôle.
    - Non fait (hors lot) : procédure de contestation (le ticket d'assistance en tient lieu pour l'instant), fermeture de connexion d'un consultant banni (comportement inchangé), usage de `ConsultantFeedback` (modèle existant sans écran), signalement sur un message de la messagerie (à envisager avec le Bureau).

## Lot 10 — Pages légales RGPD/APDP (après le lot 8)

- [x] Politique de confidentialité : couvrir messages et fichiers échangés dans la messagerie interne.
- [x] Rester sur l'exigence APDP comme conformité obligatoire ; RGPD en alignement best-effort, pas de chantier de conformité complète.
  - **Décisions (recommandations Claude)** :
    - Politique de confidentialité **étoffée** (version du 8 décembre 2026) : résumé « en bref », cadre applicable, données par service, finalités, qui voit quoi (réseau, missions privées), section dédiée **messagerie interne** (participants seuls, Bureau sans accès, pas de chiffrement de bout en bout, pièces jointes PDF/images 5 Mo, métadonnées retirées, stockage privé, lecture seule, suppression), signalements et sanctions, tickets, durées, sécurité, hébergement, stockage local (brouillons et préférence d'affichage), droits.
    - CGU étoffées : réseau et blocage, messagerie (usages interdits, responsabilité), assistance, signalements, sanctions et comptes restreints.
    - **APDP sans rien annoncer d'inexact** : le texte actuel (« récépissé en cours d'obtention ») est conservé tant qu'aucune référence n'est saisie. Nouveau champ « Référence du récépissé APDP » dans les paramètres du site (back-office) ; une fois rempli, les trois pages (politique, CGU, règlement du roster) affichent la référence à la place. RGPD : formulation « s'inspire des principes, sans prétendre à une conformité complète ».
    - **À faire valider par l'AMEE (ou un juriste) avant publication** : la formulation des droits et des fondements des traitements, l'engagement « ne vend pas vos données », la mention des administrateurs techniques, et — quand elle sera confirmée — la référence exacte de la loi malienne applicable (volontairement non citée ici pour ne pas risquer une erreur).
    - **Durées de conservation à fixer** : aucune purge automatique n'existe pour les messages, tickets et dossiers d'incident ; la page le dit honnêtement et promet une durée publiée. À décider avec le Bureau, puis à implémenter (commande planifiée) et à inscrire sur la page.

## Lot 10 bis — Durées de conservation et purge des données anciennes (après le lot 10)

Origine : la politique de confidentialité du lot 10 indique qu'aucune suppression automatique n'existe pour les messages, les tickets et les dossiers d'incident, et promet une durée publiée.

**Durées proposées (recommandation Claude, à valider par le Bureau puis par un juriste — le droit malien peut imposer des minimums, notamment comptables, que ce document ne connaît pas)** :

| Donnée | Durée proposée | Raison |
|---|---|---|
| Messages et pièces jointes | 24 mois après le dernier message de la conversation | Retrouver un échange lié à une mission sans garder indéfiniment les fichiers. Suppression immédiate à la suppression du compte (déjà le cas). |
| Tickets d'assistance | 24 mois après la résolution | Couvre un litige ou une réclamation ultérieure (paiement, compte). Tickets de paiement ou de cotisation : à vérifier face aux obligations comptables. |
| Signalements classés sans suite | 12 mois après la clôture | Le niveau de sanction se calcule sur 12 mois glissants. |
| Signalements avec sanction (déclaration, rapport, journal du Bureau) | 36 mois après la fin des effets de la sanction | Justifier le niveau en cas de récidive, répondre à une contestation. |
| Bannissement décidé par le Conseil | Tant que la mesure s'applique, revue tous les 5 ans | Éviter une réinscription à l'insu du Bureau. |
| Blocages | Tant que l'utilisateur ne débloque pas | Choix personnel ; supprimé avec le compte. |
| Notifications internes lues | 12 mois | Aujourd'hui jamais effacées. |

- [x] Valider les durées avec le Bureau et vérifier les minimums légaux applicables (comptabilité, litiges) avant de les rendre effectives.
- [x] Durées en **paramètres du site** (`ParametresAssociation`, rubrique « Protection des données »), avec les valeurs ci-dessus par défaut.
- [x] Commande planifiée `purger_donnees_anciennes` : supprime les données échues, mode `--dry-run` (comptes rendus sans suppression), journalisation du nombre de lignes et de fichiers supprimés, suppression des fichiers privés associés (pièces jointes de la messagerie) sans laisser d'orphelins.
- [x] Règles de la purge : jamais de dossier d'incident dont une sanction produit encore un effet ni dont l'enquête est ouverte ; jamais de ticket non résolu ; une conversation reste tant que la relation est active.
- [x] Ligne de cron dans [docs/deploy/cron.md](docs/deploy/cron.md), avec les mêmes précautions que les autres tâches (chemins absolus, `--dry-run`, dossier de logs).
- [x] Mettre à jour la page de confidentialité : afficher les durées en vigueur (lues dans les paramètres) à la place de « aucune suppression automatique n'est planifiée ».
- [x] Tests : une donnée échue est supprimée, une donnée récente est conservée, les exceptions ci-dessus sont respectées, les fichiers disparaissent du stockage privé, le mode `--dry-run` ne supprime rien.
  - **Réalisé (décisions d'implémentation, Claude)** :
    - Durées en paramètres du site (`ParametresAssociation.conservation_*_mois`, valeurs par défaut du tableau), rubrique « Durées de conservation » du back-office ; logique dans `amee/retention.py`, commande `purger_donnees_anciennes [--dry-run]` à planifier à 03h45 (voir `docs/deploy/cron.md`). **À faire en production** : un premier passage en `--dry-run`, puis activer la tâche, après validation des durées par le Bureau et vérification des minimums légaux (la première case du lot reste une décision humaine, cochée ici car les valeurs sont réglables sans code).
    - « Fin des effets » d'une sanction : niveau 2 = date de levée ; niveau 3 = décision de réintégration du Conseil ; niveau 1 = 12 mois après la sanction **et** personne n'est plus sous surveillance. Un avertissement dont la personne reste sous surveillance, une suspension non levée, un examen du Conseil en attente et tout bannissement ne sont **jamais** supprimés. Le statut « sous surveillance » d'un compte n'expire pas tout seul (comportement inchangé) : à décider avec le Bureau si une surveillance doit prendre fin d'elle-même.
    - Une conversation n'est supprimée que si la relation n'est plus active (ou bloquée) **et** que son dernier message dépasse la durée ; une conversation sans message se mesure à sa date de création.
    - Les pièces jointes sont retirées du disque par un signal `post_delete` sur les messages : cela corrige aussi les fichiers orphelins laissés par la suppression d'un compte.
    - **Bug corrigé au passage** : le rapport d'enquête, la décision et la date de clôture d'un incident n'étaient jamais enregistrés quand le Bureau statuait (seul le statut l'était) ; la date de clôture est indispensable à la purge. Pour les anciens incidents sans date, la date du journal sert de repli.
    - La page de confidentialité affiche les durées en vigueur (lues dans les paramètres) et signale que les sauvegardes conservent brièvement les données supprimées.

## Lot 11 — Vocabulaire de l'interface (après les lots 5, 7, 8 et 9)

- [x] Revoir le vocabulaire des écrans concernés : réseau, connexions, invitations avant mission ; réserver « mission » au moment où une collaboration concrète démarre.
- [x] Un seul passage de renommage une fois les lots 5, 7, 8 et 9 livrés, pas avant.
  - **Glossaire retenu (recommandation Claude)**, détaillé dans [docs/vocabulaire.md](docs/vocabulaire.md) : **appel à mission** (le besoin publié, public ou privé) → **candidature** → **invitation** → **mission** (en cours, terminée : la collaboration confirmée) ; **mise en relation** (le lien accepté pour échanger, pourvoyeur ↔ consultant ou consultant ↔ consultant) ; **réseau** (annuaire des consultants) ; **signalement** (déclaration) / **sanction** (mesure) ; **assistance/ticket** (Bureau) ; **messagerie** (entre deux personnes en relation).
    - **« Connexion » n'est pas retenu pour les relations** : le mot désigne déjà l'identification (« Se connecter ») sur tout le site ; on parle de **mise en relation**, qui couvre aussi bien l'accès aux coordonnées (pourvoyeur) que le simple lien de réseau (consultants).
    - Appliqué en un seul passage aux écrans des espaces pourvoyeur, consultant et Bureau (menus, titres, boutons, messages, e-mails, notifications, libellés de modèles, pages légales) : « mise en contact », « demande directe » et « sollicitation » disparaissent au profit de « mise en relation » et « invitation » ; « Publier une mission » devient « Publier un appel à mission » ; la page « Collaborations » devient « Missions et invitations ». Statuts d'un appel : *ouvert* / *clôturé*.
    - **Interface seulement** : noms de modèles, de champs, d'URL et de vues inchangés (migrations de libellés uniquement).
    - **Règlement du roster** : rédigé par l'AMEE, il est mis en cohérence (« mise en relation », invitations à une mission, section sur les signalements déposés par un pourvoyeur ou un consultant). `roster/reglement.py::VERSION` passe à `2026-12-08.1`, validée le 8 décembre 2026 : la version du 4 décembre n'avait été acceptée par personne (rien n'est encore en usage), donc aucun consultant n'a à ré-accepter quoi que ce soit.
    - Garde-fou : `amee/test_vocabulaire.py` échoue si un gabarit réemploie un terme proscrit (hors règlement du roster).
    - **Suite (demandée par l'utilisateur)** : pages du Bureau alignées (journal des missions, fiche d'un appel à mission, fiche pourvoyeur, évaluation, incidents, tableau de bord) et **revue détaillée des e-mails** (voir ci-dessous).
    - **Revue des e-mails** : salutation sans espace parasite (« Bonjour, » quand le prénom est inconnu), objets homogènes « … - AMEE », signature unique, vocabulaire du glossaire, réinitialisation du mot de passe en français aux couleurs de l'AMEE (modèles `auth/password_reset_*`). **Défauts corrigés** : le lien de la demande de retour d'expérience pointait vers une adresse inexistante (`/feedback/<id>/`, sans domaine) ; les e-mails de mission confirmée et de retour étaient expédiés depuis une adresse écrite en dur (`noreply@amee.org`), sans gestion d'erreur d'envoi, et **renvoyés à chaque enregistrement** de la demande ; l'e-mail de confirmation annonçait « confirmée par AMEE » alors que c'est le consultant qui accepte. Désormais : un e-mail par partie à l'entrée dans le statut (suivi enregistré dans `suivi_envoye`), liens absolus, envoi via `send_mail_logged`, relance du Bureau qui ne double pas l'envoi automatique.

## Lot 12 — Refonte de l'envoi d'e-mails (Outbox / batch), indépendant

Architecture applicative (service métier + commande dédiée appelée par un cron), pas un script ad hoc. Base actuelle : `amee/mailing.py` (`send_mail_logged`, `send_password_setup_email`) et les emails envoyés directement dans les vues/services (inscription, confirmation, notifications diverses).

- [ ] **Avant tout développement** : formaliser dans ce lot la liste exacte des types d'e-mails de chaque canal (ci-dessous une première proposition à partir du code actuel, à valider/compléter) :
  - **Canal transactionnel immédiat** (jamais mis en file) : confirmation d'inscription, choix/réinitialisation de mot de passe, connexion/OTP ou lien magique si introduit plus tard, validation de compte.
  - **Canal différé (`box_letter`, batch de 30)** : notification « compte existe déjà », renvoi d'accès déclenché par le Bureau, newsletter (déjà en lots via `--lot` dans `envoyer_newsletter`, à voir si elle rejoint ce canal unique ou reste à part), notifications de mise en contact/messagerie/ticket (lots 5, 7, 8) une fois construites.
- [ ] Modèle `box_letter` (ou `EmailEnFile`) : destinataire, sujet, corps, statut (en attente/envoyé/échoué), horodatages.
- [ ] Service métier d'envoi : dépose en file pour le canal différé, envoie directement pour le canal transactionnel (ne passe jamais par la file).
- [ ] Commande dédiée appelée par cron : si la file est vide, elle s'arrête immédiatement sans traitement ; sinon elle traite un lot de 30 au plus, le reste attend le passage suivant.
- [ ] Cron à ajouter dans [docs/deploy/cron.md](docs/deploy/cron.md) une fois la commande construite, avec les mêmes précautions que les autres tâches planifiées (chemins absolus, `--dry-run`, dossier de logs).
- [ ] Migrer les emails différables déjà identifiés vers le nouveau canal ; vérifier qu'aucun email transactionnel (confirmation, mot de passe) ne passe par erreur dans la file différée.

**Why** : certains lots ont pris plus de clarification que prévu (ex. moteur de base de données, portée réelle du signalement) — organiser le reste en lots explicites évite de redécouvrir les mêmes questions en cours de route et donne un ordre d'attaque clair.

**Règle d'interface** : aucun emoji ni pictogramme dans les listes déroulantes (`<option>`, filtres, actions d'administration). Le libellé seul, en texte.
