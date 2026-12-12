# Lots livrés (18, 19, 21, 22, 23, 24)

> Profil : Architecte applicatif. Régime : figé daté (2026-12-12), sans autorité : photographie des lots livrés au moment du tri, jamais réécrite.

Suite de [lots-livres.md](lots-livres.md). Le détail des décisions est conservé tel qu'il était dans TODO.md ; les documents de conception cités sont dans [docs/conception/](../conception/README.md) et leur contenu a été reversé dans les parcours, le vocabulaire et la charte (lot 24).

## Lot 18 — Navigation du pourvoyeur

Conception : [navigation-pourvoyeur.md](../conception/navigation-pourvoyeur.md). Dépend de 13.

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

Conception : [messagerie.md](../conception/messagerie.md). Dépend de 14 et 18.

- [x] Bouton « Écrire » (ou « Demander une mise en relation ») sur fiche consultant, annuaire, réseau, mises en relation, fiche d'appel, invitation, mission.
- [x] Bouton « Nouveau message » dans la messagerie, avec recherche parmi toutes les relations acceptées.
- [x] Une candidature reçue vaut accord de contact pour cet appel.
- [x] Conversations en lecture seule avec la raison affichée (privé, bloqué, restreint).
- [x] État vide avec les liens utiles.
- [x] Pas d'indicateur « en ligne » ni « vu à ».

Décisions de livraison (2026-12-11) : le bouton « Écrire » est un composant unique (`{% bouton_ecrire personne %}`, messagerie/templatetags) : il affiche « Écrire » si l'échange est permis, « Demander une mise en relation » quand un lien de demande est fourni (fiche du consultant), un bouton désactivé avec la raison si le compte est restreint, et rien sinon. Placé sur la fiche et l'annuaire du pourvoyeur, Mes mises en relation, Invitations, Missions, candidatures de l'appel, réseau du consultant, accès accordés, invitation et mission côté consultant. Une candidature reçue ou une mission confirmée ou terminée vaut accord de contact (la relation se calcule, rien n'est stocké). « Nouveau message » propose toutes les relations avec recherche. Raison affichée en lecture seule : compte restreint, compte inactif, relation retirée ; la raison « profil privé » viendra avec le lot 22, et une personne bloquée reste masquée comme avant.

## Lot 21 — Groupe de gestion

Conception : [identite-visibilite-acces.md](../conception/identite-visibilite-acces.md). Dépend de 13. Migration de données.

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

Conception : [identite-visibilite-acces.md](../conception/identite-visibilite-acces.md). Dépend de 14 et du cadrage 23. Migration de données.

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

Conception : [identite-visibilite-acces.md](../conception/identite-visibilite-acces.md). À faire avant la partie identité du lot 22.

- [x] Inventaire des champs de `User`, `Membership` et `ConsultantProfile` : doublons, lieu de l'identité de base, champs à masquer.
- [x] Proposition de répartition cible et de migration, validée par toi avant tout code.
- [x] Résultat noté sous le lot ; éventuellement de nouveaux lots issus de l'étude.

Résultat (2026-12-12) : étude dans [cadrage-modeles-identite.md](../conception/cadrage-modeles-identite.md). Neuf doublons ou ambiguïtés relevés, dont un défaut (cinq gabarits du pourvoyeur lisent `membership.photo`, champ inexistant) et un écart important : `publication_publique` veut dire « montrer mon nom » alors que le lot 22 le remplace par « privé = absent de l'annuaire ». Répartition proposée : visibilité et consentement réseau sur `User`, adhésion en instantané, profil consultant, table `Consentement`, pas de fusion des diplômes ni des CV. Proposition validée le 2026-12-12 (les cinq points tranchés : oui). Les correctifs sans risque ont été faits : photos des candidats, nom au lieu de `username`.

## Lot 24 — Reversement documentaire

- Parcours mis à jour : [membre-consultant](../parcours/membre-consultant.md) (visible ou privé, consentement), [bureau-et-roles](../parcours/bureau-et-roles.md) (groupe de gestion), [pourvoyeur-client](../parcours/pourvoyeur-client.md) (profils visibles, Écrire, mises en relation).
- [Charte des espaces connectés](../charte-ui/charte-espaces-connectes.md) : liste recherchable, bouton « Écrire », actions groupées, règle des filtres.
- [Vocabulaire](../vocabulaire.md) : Écrire, profil visible ou privé, registre, groupe de gestion.
- Documents de `docs/conception/` marqués « livré » avec leurs écarts.
