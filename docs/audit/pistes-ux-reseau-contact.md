# Pistes d'évolution — interface et réseau de contacts (notes du 2026-12-07)

> **Nature de ce document** : notes prises par le responsable du projet pendant une tournée des interfaces, en parallèle du travail en cours sur la phase backend (P4-1). Ce n'est pas encore une liste de décisions tranchées comme les décisions déjà actées : plusieurs points changent le modèle du produit et doivent être confirmés avant tout développement. Document figé : voir la correction datée en fin de document (section « Décisions prises le 2026-12-07 ») pour l'arbitrage effectif des points ouverts. Statuts utilisés :
> - **BUG** : correctif, pas de débat.
> - **A FAIRE** : évolution admise, reste à cadrer dans le détail.
> - **A CONFIRMER** : décision à prendre, notamment quand elle revient sur un choix déjà acté ailleurs.
> - **DEJA FAIT** : la fonctionnalité existe déjà, signalé pour éviter un doublon.

## 0. Ce qui existe déjà et répond en partie à la demande

Avant de lister les écarts, un point important : la demande « la mise en contact ne doit pas être forcément liée à une mission » est **DEJA FAIT**. Déjà construit (voir l'historique git : phase 3 bis) : `interactions.DemandeContact` permet déjà une demande directe pourvoyeur → consultant, mission optionnelle, avec garde-fous (une demande vivante par couple, délai de 30 jours après refus/retrait, plafond de 20 demandes en attente par pourvoyeur). Le point qui reste réellement ouvert, ce n'est pas le lien à la mission, mais : la demande consultant → consultant (n'existe pas), la messagerie interne (n'existe pas, voir section 4), et le fait que le pourvoyeur ne doit pas voir les autres pourvoyeurs (à vérifier dans l'état actuel du roster/espace pourvoyeur).

## 1. Correctifs rapides (BUG, pas de débat)

| Point | Détail |
|---|---|
| Dashboard pourvoyeur | Retirer le bloc actualités : ce rôle n'a pas accès à cette rubrique, elle ne doit pas apparaître sur son tableau de bord. |
| Brouillon de formulaire consultant (zone géographique) | Le mécanisme de brouillon (`web_public/static/web_public/js/amee-forms.js`, déjà en place pour l'inscription) affiche un message « Ancienne saisie conservée : Bamako, Mali... » qui bloque visuellement le formulaire sans action possible. Il faut une action claire (reprendre la saisie / effacer le brouillon), pas un bandeau qui couvre le formulaire sans suite. A vérifier si le bug est générique au mécanisme de brouillon ou spécifique à ce formulaire. |
| Langue(s) du profil consultant | Remplacer le champ actuel par un formset répétable (bouton « + ajouter une langue »), sans valeur pré-remplie de type « je ne parle pas cette langue » : liste vide par défaut, choix réel de l'utilisateur. |

## 2. Formulaires : wizard et secteur (A FAIRE)

- **Formulaire de mission et formulaire de profil consultant** : remplacer le formulaire long par un parcours en plusieurs étapes (wizard), découpé par bloc métier cohérent (par exemple pour la mission : informations de base → compétences/secteur → conditions → visibilité), avec un récapitulatif final modifiable avant envoi. **A CONFIRMER** : découpage exact des étapes, et si on applique aussi le mécanisme de brouillon (`data-draft`) à chaque étape.
- **Secteur d'activité** : remplacer la saisie libre par une liste de référence (table dédiée ou choix fixes), avec une option « Autre » qui ouvre un champ texte libre si rien ne convient. **A FAIRE** : modéliser le référentiel de secteurs.
- **Champs « standard international » pour la mission** : la demande est d'enrichir le formulaire même si tous les champs ne sont pas toujours utiles, pour se rapprocher d'un standard international de description de mission. Proposition : ne pas importer un référentiel complet (ISO, O*NET...) qu'on ne maintiendrait pas, mais retenir quelques champs à forte valeur et faciles à exploiter (durée estimée, devise, mode de travail à distance/présentiel, niveau d'expérience requis). **A CONFIRMER** : liste définitive des champs retenus.

## 3. Visibilité des missions (A FAIRE)

- Mission publique par défaut, avec option privée choisie par le pourvoyeur.
- Mission privée partageable à des consultants désignés nommément par le pourvoyeur (« déjà travaillé avec »).

Ce point dépend du point 4 : partager une mission à « ses » consultants suppose qu'on sache tracer cette relation (réseau de contacts acceptés), donc à ordonner après la section suivante.

## 4. Réseau de contacts : changement de modèle (A CONFIRMER — impact architecture)

Le modèle de matrice de contacts proposé :

| Relation | Sens de la demande | Résultat une fois acceptée |
|---|---|---|
| Bureau ↔ tout utilisateur | les deux sens | ticket (section 5) |
| Pourvoyeur ↔ Bureau | les deux sens | ticket (section 5) |
| Pourvoyeur → Consultant | initiée **uniquement** par le pourvoyeur | réseau + envoi de missions + messagerie (section 6) |
| Consultant ↔ Consultant | les deux sens | réseau + messagerie + partage de fichiers (section 6) |

Avec opacité stricte : un consultant ne voit pas la liste des pourvoyeurs (hors ceux qui l'ont déjà contacté), les pourvoyeurs ne se voient pas entre eux, les consultants ne se voient pas entre eux hors réseau accepté.

**Analyse** :
- La brique pourvoyeur → consultant existe déjà (`DemandeContact`, voir section 0) : il s'agit de l'étendre à un deuxième cas d'usage, consultant ↔ consultant, avec un sens d'initiation différent (les deux sens autorisés au lieu d'un seul).
- Il manque un état **bloquer/refuser durablement** un utilisateur, distinct du signalement (section 7) : sans ça, la seule réponse à un contact indésirable est le signalement, disproportionné pour un cas de simple refus de contact.
- Risque de sollicitation excessive côté pourvoyeur → consultant : un plafond de demandes en attente existe déjà (20, voir section 0) pour ce sens ; prévoir un plafond équivalent pour consultant → consultant.
- **A CONFIRMER explicitement** : l'opacité pourvoyeur-pourvoyeur et consultant-consultant (hors réseau) doit être vérifiée dans l'état actuel du code (espace pourvoyeur, liste du roster), pas seulement supposée acquise.

## 5. Système de ticket Bureau ↔ utilisateurs (A FAIRE)

Demande de relance/suivi structurée par sujet, dans les deux sens (utilisateur → Bureau et Bureau → utilisateur), accessible aussi aux membres du Bureau entre eux.

**A CONFIRMER** : la frontière avec la messagerie (section 6) si celle-ci existe aussi avec le Bureau. Proposition : le ticket sert pour une demande structurée avec statut et suivi (ex. « problème de paiement », « question d'éligibilité ») ; la messagerie sert à l'échange libre dans le cadre d'une mise en contact acceptée. Sans cette distinction, deux boîtes de réception se chevauchent pour l'utilisateur.

## 6. Messagerie interne et partage de fichiers (A FAIRE — nouveau, pas dans le périmètre actuel)

Nouvelle brique : messagerie entre utilisateurs dont la demande de contact a été acceptée (pourvoyeur ↔ consultant, consultant ↔ consultant), avec partage de fichiers (5 Mo max par fichier évoqué dans la note).

**Point important à signaler** : une décision déjà actée pose aujourd'hui en principe *« Les échanges qui sortent de la plateforme ne sont pas le problème d'AMEE »* — c'est-à-dire que le modèle actuel est « débloquer les coordonnées (email, téléphone, LinkedIn), puis la conversation continue hors plateforme ». Introduire une vraie messagerie interne est un **changement de ce principe**, pas un ajout neutre. A confirmer consciemment, car cela implique :
- un modèle de données conversation/message séparé, avec stockage et quota par utilisateur (pas seulement 5 Mo par fichier, aussi un quota global) ;
- un contrôle du type de fichier réel à l'upload (déjà posé pour les autres pièces jointes) et une réflexion antivirus ;
- des notifications (in-app + email) pour chaque nouveau message, sinon la messagerie reste invisible pour un utilisateur qui ne revient pas spontanément ;
- un traitement RGPD/APDP supplémentaire : messages et fichiers échangés sont des données personnelles de plus à couvrir dans la politique de confidentialité.

### 6 bis. Faut-il passer à ASGI pour les notifications et le temps réel ? (A CONFIRMER)

Question posée en complément de la section 6 : la messagerie et les notifications (demandes de contact, tickets, nouveaux messages) doivent-elles passer par ASGI (Django Channels, WebSockets) pour du temps réel ?

**Avis : pas maintenant, pour une raison d'hébergement avant tout technique.** ASGI pour du temps réel suppose des connexions WebSocket longues et, dès que plusieurs processus tournent, une couche de diffusion partagée (Redis en pratique pour Channels). Ce n'est pas qu'une bascule de code : c'est un changement du modèle de déploiement, à vérifier avec l'hébergeur retenu (contrainte déjà connue : Django 5.2 imposé par l'hébergeur, voir les contraintes de déploiement) avant d'investir du temps dessus. Un hébergement partagé classique ne garantit ni connexions longues ni Redis disponible ; y aller sans l'avoir vérifié risque de livrer une fonctionnalité qui ne tient pas en production.

**Proposition concrète :**
- Démarrer en WSGI classique : un compteur de notifications et la liste des messages rafraîchis par une requête AJAX simple à intervalle court (15 à 30 s, ou au focus de la page). Ça couvre l'essentiel du besoin (« je vois qu'il y a du nouveau sans recharger ») sans aucune nouvelle dépendance d'infrastructure.
- Ne basculer vers ASGI/Channels que si deux conditions sont réunies : l'hébergement cible le permet (connexions longues, Redis ou équivalent disponibles) et le besoin de vrai temps réel est confirmé par l'usage (pas juste « ce serait plus moderne »). Dans l'intervalle, le polling suffit pour une messagerie entre quelques dizaines à quelques centaines d'utilisateurs.
- Si le besoin de temps réel devient fort avant un changement d'hébergement, une alternative plus légère qu'ASGI existe : notifications web push (API Push du navigateur), qui ne demande pas de connexion permanente côté serveur Django, seulement un service d'envoi externe.

## 7. Signalement, enquête et sanctions intégrés au système (A CONFIRMER — revient sur une décision déjà prise)

**Point important à signaler** : une décision déjà actée (section Sanctions du cadrage roster) indique : *« Cadrage du signalement : hors système pour cette phase »* — un pourvoyeur qui veut signaler un problème écrit ou appelle le Bureau, qui ouvre ensuite l'incident et la sanction dans le système lui-même. La note actuelle va plus loin : signalement **par les utilisateurs connectés entre eux** (pas seulement pourvoyeur → Bureau), avec enquête menée par le Bureau et sanction possible.

Ce n'est pas incohérent avec les principes déjà posés (*« Un incident ne sanctionne pas directement »*, enquête puis sanction suivie dans le temps, suivi assuré par le Bureau), mais c'est **un changement de périmètre explicite** : le signalement entrerait dans le système comme fonctionnalité utilisateur, et non plus seulement comme point d'entrée hors-ligne vers le Bureau. A confirmer avant tout développement, et si confirmé :
- traçabilité des actions du Bureau (qui a sanctionné quoi, pourquoi, quand) ;
- statut de compte restreint/suspendu réutilisable pour pourvoyeur et consultant (la base existe déjà côté sanctions consultant) ;
- articulation avec le signalement d'incident déjà existant pendant le feedback de mission (`incident_signale`, `description_incident`), pour ne pas créer deux circuits parallèles.

## 8. Profils enrichis (pourvoyeur et consultant) (A FAIRE)

Accord de principe pour enrichir les deux profils. Point d'attention : un profil enrichi n'a de valeur que s'il est consultable rapidement (voir section 9) — sinon la saisie s'alourdit sans que l'information soit lue. **A CONFIRMER** : liste des champs ajoutés par rôle.

## 9. Harmonisation de l'affichage (ressources / articles / opportunités) (A FAIRE)

Donner le choix liste/carte à l'utilisateur plutôt qu'imposer un format. **A CONFIRMER** : préférence mémorisée globalement pour toute l'application, avec possibilité de override par section, plutôt qu'un choix répété à chaque visite ou section par section sans mémorisation.

## 10. Vocabulaire (mission, contact, invitation) (A FAIRE, dépend des sections 4 et 6)

Si le contact/réseau devient le point d'entrée (et la mission une conséquence d'une relation établie, pas l'inverse), le vocabulaire de l'interface devrait suivre : parler de réseau, connexions, invitations avant de parler de missions, et réserver « mission » au moment où une collaboration concrète démarre. A traiter après que les sections 4 à 7 soient tranchées, pas avant, pour ne pas renommer deux fois.

## Récapitulatif des points à trancher avant tout développement

1. Opacité pourvoyeur-pourvoyeur / consultant-consultant hors réseau : à vérifier dans le code actuel, pas supposer acquis (section 4).
2. Ouverture de la demande de contact consultant ↔ consultant, dans les deux sens (section 4).
3. État « bloquer » un utilisateur, distinct du signalement (section 4).
4. Frontière ticket Bureau / messagerie (section 5).
5. Messagerie interne : confirmer le changement du principe « les échanges hors plateforme ne sont pas le problème d'AMEE » (section 6).
5 bis. ASGI/temps réel : rester en WSGI avec rafraîchissement périodique pour l'instant ; revoir seulement si l'hébergement change et si le besoin de vrai temps réel est confirmé (section 6 bis).
6. Signalement intégré entre utilisateurs + enquête + sanction : confirmer le changement de la décision « hors système pour cette phase » (section 7).
7. Liste des champs retenus pour l'enrichissement des formulaires mission/profil (sections 2 et 8).
8. Découpage des étapes des wizards mission et profil consultant (section 2).

**Why** : garder trace de ces notes avant qu'elles ne se perdent pendant que le travail en cours (P4-1) avance, et éviter que des décisions déjà prises (signalement hors système, demande de contact déjà directe) soient redéveloppées ou recadrées sans s'en rendre compte.

## Décisions prises le 2026-12-07 (correction datée, document figé non réécrit)

Arbitrage des points « à confirmer » listés ci-dessus, pris en échange avec le responsable du projet le jour même de la rédaction des notes.

| Point (section) | Décision |
|---|---|
| Contact consultant ↔ consultant (4) | **Oui**, ouverture dans les deux sens, en réutilisant `DemandeContact` avec un plafond de demandes en attente équivalent à celui du sens pourvoyeur → consultant. |
| État « bloquer » (4) | **Oui**, ajouté comme état distinct du signalement. |
| Opacité pourvoyeur/consultant hors réseau (4) | **Vérifiée dans le code** : aucune vue n'expose de liste de pourvoyeurs à un pourvoyeur ni à un consultant, et la seule vue de type annuaire (`ExpertListView`, `portals/client_expert_views.py:22`) est correctement réservée aux pourvoyeurs consultant la liste des consultants. Aucune violation constatée. Point de vigilance pour le développement du contact consultant ↔ consultant : appliquer le même filtrage par rôle (`PortalAccessMixin`) à toute nouvelle vue de liste, pour ne pas introduire la fuite qui n'existe pas aujourd'hui. |
| Frontière ticket Bureau / messagerie (5) | **Actée telle que proposée** : ticket = demande structurée avec statut et suivi ; messagerie = échange libre dans une mise en contact acceptée. |
| Messagerie interne, changement du principe « hors plateforme » (6) | **Confirmé, en version réduite.** Partage de fichiers conservé mais encadré : 5 Mo max par upload, quota global par utilisateur à préciser, et contrôle du type de fichier par vérification du type MIME réel (pdf, jpeg/jpg, images) plutôt qu'un contrôle antivirus complet jugé trop lourd pour cette phase. Les autres corollaires de la section 6 (notifications in-app + email, traitement RGPD/APDP) restent à cadrer. |
| ASGI/temps réel (6 bis) | **Confirmé : on reste en WSGI** avec rafraîchissement périodique (polling AJAX). Pas de bascule vers ASGI/Channels pour cette phase. |
| Signalement intégré, enquête, sanction (7) | **Oui, on l'intègre maintenant** : changement de périmètre assumé par rapport à la décision « hors système pour cette phase ». Reste à cadrer : traçabilité des actions du Bureau, statut compte restreint/suspendu réutilisable pour pourvoyeur et consultant, articulation avec l'incident de mission déjà existant (`incident_signale`, `description_incident`). |
| Préférence d'affichage liste/carte (9) | **Mémorisation globale avec possibilité d'override par section.** |

### Décisions prises le 2026-12-07 (suite, même journée)

| Point (section) | Décision |
|---|---|
| Champs « standard international » de la mission (2) | **Validée telle que proposée** : durée estimée, devise, mode de travail (distance/présentiel/hybride), niveau d'expérience requis. |
| Champs enrichis des profils pourvoyeur et consultant (8) | **On reste sur l'existant.** Le responsable du projet s'en remet au jugement de Claude ; les champs actuels des deux profils sont jugés déjà suffisants. Pas d'enrichissement pour cette phase. |
| Découpage du wizard mission (2) | **Validé tel que proposé** : informations de base → compétences/secteur → conditions → visibilité, récapitulatif final modifiable. |
| Wizard du profil consultant — en fait le formulaire de candidature au roster (2) | **Oui, un wizard en 5 étapes**, après vérification qu'il n'existait aucune trace de ce travail (ni commit, ni doc) : 1) Éligibilité & CV, 2) Formation (diplômes), 3) Profil professionnel (titre, résumé, secteurs, séniorité, domaines), 4) Langues & mots-clés (répétables), 5) Coordonnées pro, visibilité & règlement, avec récapitulatif modifiable avant envoi. Formulaire concerné : `ConsultantApplicationForm` / vue `roster_profile` (`portals/roster_views.py:129`), ~20 champs sur une seule page aujourd'hui. Le profil membre de base (`member_profile`/`edit_profile`) reste court et ne justifie pas de wizard : pas de changement là. |
| Quota global de stockage de la messagerie (6) | **Pas de quota global pour le lancement.** On reste sur la seule limite déjà actée (5 Mo max par fichier) pour le MVP ; un quota global sera chiffré plus tard selon les retours d'usage réels. |
| RGPD/APDP pour la messagerie (6) | **L'APDP est la conformité exigée** (obligatoire, pages légales adaptées en conséquence pour couvrir messages et fichiers échangés). **Le RGPD est suivi en alignement, pas en exigence stricte** : appliqué quand ça ne contraint pas le produit, sans objectif de conformité RGPD complète pour cette phase. |
| Signalement intégré (7) — précision du périmètre | **Changement de modèle confirmé** : le signalement devient une action possible **depuis une mission**, ouverte au pourvoyeur comme au consultant impliqués. Il **remplace** le signalement actuel porté par le feedback de fin de mission (`incident_signale`, `description_incident` dans `quality_control`) plutôt que de s'y ajouter : un seul circuit de signalement au lieu de deux. Reste à cadrer avant développement : migration/suppression des champs `incident_signale`/`description_incident` ou réutilisation de leurs données, traçabilité des actions du Bureau, statut compte restreint/suspendu pour pourvoyeur et consultant. |
| Design system / formulaires (point ajouté hors périmètre initial) | **Confirmé : au fil du temps**, pas de chantier ni de priorisation d'écran séparée pour l'instant. |

### Point ajouté hors périmètre initial des notes : absence de design system pour les formulaires

Au-delà du wizard du profil consultant, le responsable du projet signale plus largement que :
- la page d'affichage du profil consultant reste à redessiner (présentation actuelle jugée insatisfaisante) ;
- le formulaire de modification du profil consultant reste à redessiner ;
- plus généralement, la plupart des formulaires de l'application n'appliquent pas un patron (design system) commun — constat cohérent avec la charte UI des espaces connectés ([docs/charte-ui/charte-espaces-connectes.md](../charte-ui/charte-espaces-connectes.md)), qui est elle-même au statut « proposition à relire » et dont l'en-tête indique déjà que le code n'applique pas la charte de façon homogène.

**Décision** : ne pas traiter ce chantier d'un coup. Corriger au fil du développement, écran par écran, en s'appuyant sur la charte UI des espaces connectés comme référence à faire respecter progressivement plutôt qu'en un lot séparé. Pas de nouvelle liste de pages à redessiner pour l'instant.
