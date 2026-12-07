# Écarts restant à traiter

Mis à jour le 2026-12-07. Liste de travail courante : ne contient **que des tâches encore ouvertes**, classées par priorité. Les audits de recherche, de chiffrage et les décisions par thème qui ont servi à les identifier sont clos ; une fois leurs écarts traités ou tranchés, ils ont été retirés de `docs/audit/` pour garder une lecture claire. Ce fichier et [pistes-ux-reseau-contact.md](pistes-ux-reseau-contact.md) (évolutions à confirmer, pas encore des tâches) sont les deux seuls documents courants de ce dossier.

**Règle de suivi :** dès qu'une ligne est réalisée, vérifiée et, lorsqu'une décision est nécessaire, validée par toi, elle est **supprimée de ce fichier**. Il n'y a pas de section « fait ». Tu prends les décisions métier et de publication indiquées ci-dessous ; les correctifs techniques peuvent être préparés avant ta validation.

## P1 — À régler avant la mise en production

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| APDP | Obtenir le récépissé demandé à l'APDP puis renseigner sa référence exacte dans les informations du site. La politique de confidentialité indique actuellement que la démarche est en cours. | Le numéro et la portée du récépissé sont vérifiés à réception, sans annoncer une conformité non confirmée. |
| Exploitation | Configurer et vérifier sur LWS les tâches planifiées (purge des inscriptions, levée des suspensions et newsletter), puis effectuer le contrôle de déploiement sur l'environnement cible. | Les commandes s'exécutent selon le calendrier retenu et `check --deploy` ne présente pas d'avertissement inexpliqué. |

## P2 — Important

Les tâches ci-dessous viennent des décisions actées dans [pistes-ux-reseau-contact.md](pistes-ux-reseau-contact.md) ; le détail et la justification de chaque décision restent dans ce document, pas recopiés ici.

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| Bugs rapides, 3 écrans | Dashboard pourvoyeur : retirer le bloc actualités. Brouillon de formulaire consultant (zone géographique) : remplacer le bandeau bloquant par une action claire (reprendre / effacer). Langues du profil consultant : remplacer le champ actuel par un formset répétable, sans valeur pré-remplie. | Pas de critère à valider, correctifs directs. |
| Réseau de contacts : consultant ↔ consultant + blocage | Ouvrir `DemandeContact` à l'initiation dans les deux sens pour le couple consultant ↔ consultant (plafond de demandes en attente équivalent au sens pourvoyeur → consultant), et ajouter un état « bloquer » un utilisateur, distinct du signalement. | Même garde-fous que le sens pourvoyeur → consultant existant (une demande active par couple, délai de 30 jours après refus/retrait) ; toute nouvelle vue de liste applique le même filtrage par rôle que `ExpertListView`/`PortalAccessMixin`. |
| Secteur d'activité : référentiel | Remplacer la saisie libre du secteur d'activité (profil pourvoyeur) par une liste de référence, avec une option « Autre » ouvrant un champ texte libre. | Modèle du référentiel à proposer ; pas de perte des valeurs déjà saisies en base lors de la migration. |
| Champs « standard international » de la mission | Ajouter au formulaire de mission : durée estimée, devise, mode de travail (distance/présentiel/hybride), niveau d'expérience requis. | Champs optionnels, pas de régression sur les missions déjà créées. |
| Wizard mission | Transformer le formulaire de mission en wizard à 4 étapes déjà décidé : informations de base → compétences/secteur → conditions → visibilité, avec récapitulatif modifiable avant envoi. | Pas de régression sur les missions déjà en cours de création (brouillons). |
| Wizard roster | Transformer `ConsultantApplicationForm` / vue `roster_profile` (`portals/roster_views.py:129`), aujourd'hui une page unique d'environ 20 champs, en wizard à 5 étapes déjà décidé : 1) Éligibilité & CV, 2) Formation (diplômes), 3) Profil professionnel, 4) Langues & mots-clés (répétables), 5) Coordonnées pro, visibilité & règlement. | Récapitulatif modifiable avant envoi final ; pas de régression sur les candidatures déjà en cours (profils à statut non `VALIDE` avec des champs partiellement remplis). |
| Préférence d'affichage liste/carte | Mémoriser la préférence liste/carte (ressources, articles, opportunités) globalement par utilisateur, avec possibilité d'override par section. | Préférence conservée d'une visite à l'autre. |
| Visibilité des missions | Mission publique par défaut, avec option privée choisie par le pourvoyeur et partage nommé à des consultants désignés (« déjà travaillé avec »). **À faire après** la tâche « Réseau de contacts » ci-dessus : le partage nommé suppose de savoir tracer cette relation. | Portée exacte du partage nommé (limité au réseau accepté, ou saisie libre d'emails) à valider au moment de l'implémentation. |

### Décidé mais pas encore une tâche exécutable (reste à concevoir avant de rejoindre ce tableau)

- **Système de ticket Bureau ↔ utilisateurs** et **messagerie interne avec partage de fichiers** (sections 5 et 6 de [pistes-ux-reseau-contact.md](pistes-ux-reseau-contact.md)) : la frontière entre les deux est actée, la messagerie est confirmée en version réduite (5 Mo/fichier, contrôle MIME, pas de quota global pour le lancement), mais ni l'un ni l'autre n'a de modèle de données ou d'écrans conçus. Rester en WSGI avec rafraîchissement périodique (pas d'ASGI) est déjà tranché pour leurs notifications.
- **Signalement depuis une mission**, en remplacement du signalement actuel porté par le feedback (section 7) : le sens du changement est confirmé, mais la migration des champs `incident_signale`/`description_incident`, la traçabilité des actions du Bureau et le statut compte restreint/suspendu pour les deux rôles restent à cadrer.
- **Mise à jour RGPD/APDP des pages légales** pour couvrir messages et fichiers échangés : dépend de la messagerie interne ci-dessus, pas encore à faire isolément.
- **Vocabulaire de l'interface** (réseau, connexions, invitations plutôt que mission en premier, section 10) : volontairement reporté après que les deux points ci-dessus (ticket/messagerie, signalement) soient conçus, pour ne pas renommer deux fois.

## P3 — Confort

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| Fichiers | Générer des miniatures (Pillow) pour les images de profil, de galerie et d'articles ; décider d'une analyse antivirus des fichiers déposés ; purger les brouillons de formulaire contenant des pièces sensibles au-delà du délai actuel. | Décision antivirus (oui/non, outil) ; le reste n'a pas de critère bloquant. |
| Outils (optionnel) | Ruff : jeu de règles modéré (erreurs, imports et variables inutilisés), migrations exclues, sans reformater tout le code. Vulture : audit ponctuel du code jamais appelé, à vérifier à la main (faux positifs fréquents avec Django). | Aucun critère de sortie : à ajouter si le temps le permet. |
