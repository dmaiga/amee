# Revue des statuts et transitions — P4

**Statut : cadrage de l’étape 6, à arbitrer avant implémentation et avant la validation finale.** Cette revue vise à réduire les états impossibles, les étapes sans responsable clair et les divergences entre écrans, données et traitements.

## Recommandation

Conserver des statuts **propres à chaque modèle**, avec des conventions communes pour leur nommage, leurs transitions, leur historique et leur présentation. Un statut d’adhésion, un statut de paiement et un statut de candidature ne représentent pas la même chose; les forcer dans un enum global créerait des combinaisons artificielles.

Chaque parcours devrait avoir une source de vérité et un graphe de transitions explicite. Le statut ne devrait représenter que la phase du dossier. L’état d’accès, l’échéance, la publication, l’éligibilité ou la présence d’un paiement doivent rester des données distinctes, ou être calculés depuis la source métier désignée.

## Inventaire initial — constats vérifiés

| Modèle / parcours | États actuels | Point de cohérence à examiner |
|---|---|---|
| `Mission` | `BROUILLON`, `ACTIVE`, `TERMINEE`, `ANNULEE` | `ACTIVE` ne garantit pas à elle seule la visibilité publique : `type_publication`, `publie_le` et `date_fin` interviennent aussi. Définir quelles dimensions déterminent le cycle de publication. |
| `MissionApplication` | `EN_ATTENTE`, `RETENU`, `REFUSE` | La clôture appartient à `Mission`, pas à la candidature. Une écriture historique du statut inexistant `TERMINEE` a été corrigée par la migration `0003_normalize_closed_applications`. La sélection crée maintenant une invitation séparée, mais aucun lien FK n’unit candidature et invitation : le rapprochement se fait par mission + consultant. |
| `ContactRequest` — invitation / collaboration de mission | `ENVOYE`, `MISSION_CONFIRME`, `MISSION_TERMINEE`, `SANS_SUITE`, `REFUSE` | Le même champ porte l’invitation, la confirmation de collaboration et sa fin. `est_collaboration_validee` recoupe en partie `MISSION_CONFIRME`. Arbitrer si ces concepts doivent rester dans un seul cycle ou devenir des dossiers explicitement liés. |
| `DemandeContact` — accès direct aux coordonnées | `EN_ATTENTE`, `ACCEPTEE`, `REFUSEE`, `RETIREE` | `ACCEPTEE` accorde l’accès; `RETIREE` révoque cet accès. Clarifier les transitions autorisées, la nouvelle demande après refus/retrait et le sens terminal de chaque état. Ce parcours ne crée pas une collaboration de mission. |
| `Membership` | `EN_ATTENTE`, `VALIDE`, `REFUSE` | Une adhésion `VALIDE` peut expirer sans changement de statut. L’accès membre actif est une condition calculée du statut et de la date d’expiration; ne pas ajouter un pseudo-statut `EXPIREE` sans définir ses conséquences et sa source de vérité. |
| `ConsultantProfile` + `eligibilite_decision` | Profil : `BROUILLON`, `SOUMIS`, `VALIDE`, `REFUSE`; éligibilité : `NON_EVALUEE`, `ELIGIBLE_OPTION1`, `ELIGIBLE_OPTION2`, `SOUMIS_CONSEIL`, `NON_ELIGIBLE` | Deux axes de décision coexistent, avec `eligibilite_validee`, `motif_reexamen` et dates associées. Définir les combinaisons permises et l’ordre entre examen d’éligibilité, adhésion et validation finale du profil. |
| `IncidentReview` | `OUVERT`, `ENQUETE`, `ANALYSE`, `CLOTURE` | Définir les transitions et les champs obligatoires à la clôture (`date_cloture`, décision, rapport) ainsi que le lien avec une éventuelle sanction et une décision du Conseil. |
| `Transaction` | `BROUILLON`, `VALIDEE`, `ANNULEE` | `appliquee_le` protège l’application d’un paiement contre un double effet; les ajustements référencent la transaction. Préciser l’immutabilité d’une transaction validée, les annulations et les corrections comptables sans écraser l’historique. |
| Inscription, compte et publication CMS | Plusieurs étapes sont calculées ou portées par booléens/dates (`EMAIL_A_CONFIRMER`, `DOSSIER_A_COMPLETER`, `publie`, `date_publication`) | Séparer phase de workflow et conditions de publication/accès; documenter les transitions sans créer des statuts redondants. |

Les clés de statut sont aujourd’hui définies par modèle, mais leurs changements sont effectués depuis plusieurs vues, services et méthodes. La validation de choix au niveau du formulaire/modèle ne suffit pas à imposer un graphe de transitions, notamment lorsque des mises à jour directes sont utilisées. L’historique explicite existe pour des décisions du roster; sa couverture varie pour les autres parcours.

## Convention proposée

1. **Clés stables et propres au domaine.** Conserver des codes internes explicites, en majuscules et sans accent; ne jamais faire dépendre la logique métier du libellé traduit. Ne pas réutiliser une même clé si son sens diffère entre modèles.
2. **Un statut = une phase.** Ne pas encoder dans le statut le rôle, l’échéance, la permission d’accès, la disponibilité ou l’état d’une autre entité.
3. **Un graphe par agrégat.** Pour chaque modèle, documenter les transitions permises, les transitions interdites, les états terminaux et les règles de réouverture. Les opérations métier doivent vérifier l’état courant et le rôle habilité côté serveur.
4. **Une transition = une commande métier.** Centraliser les changements dans des méthodes/services nommés (`accepter`, `refuser`, `cloturer`, etc.) plutôt que d’assigner des chaînes dans les vues. Les actions d’écriture passent en POST protégé CSRF et sont atomiques avec leurs effets métier.
5. **Historique pour les décisions importantes.** Définir quelles transitions exigent acteur, date, ancien/nouvel état et motif. Une notification ou un courriel part après validation de la transaction; il ne remplace jamais l’historique métier.
6. **Source de vérité unique ou lien explicite.** Quand deux modèles portent des étapes d’un même parcours, documenter leur relation dans la base plutôt que de la déduire durablement de plusieurs identifiants. Décider notamment du lien candidature ↔ invitation ↔ collaboration.
7. **Fin et annulation sans faux états.** La terminaison d’une mission ne crée pas une terminaison de candidature. Les refus, retraits, expirations et annulations gardent des significations distinctes; une correction comptable ne réécrit pas une transaction validée.
8. **Migrations contrôlées et observables.** Avant un changement de codes, inventorier les valeurs réelles en base, définir une correspondance exhaustive, prévoir une migration de données, contrôler les valeurs restantes et rendre explicite toute valeur non mappable.
9. **Écrans dérivés du même contrat.** Les filtres, compteurs, badges, prochaines étapes, notifications et destinations sont alignés sur le graphe; aucun écran ne doit inventer une valeur d’état ou un rôle attendu.

## Livrables de l’étape 6

- Une matrice par modèle : clé et libellé, sens, état initial, transitions permises/interdites, rôle qui agit, préconditions, effets, destination suivante, terminalité et règle d’historique.
- Un arbitrage d’architecture sur la relation entre `MissionApplication`, `ContactRequest` et collaboration, ainsi que sur les états séparés de `DemandeContact`.
- Une vérification des états redondants ou dérivés (notamment `est_collaboration_validee`, `eligibilite_validee`, expiration d’adhésion et publication CMS) et une règle de source de vérité pour chacun.
- Un plan de migrations des valeurs existantes, avec détection des valeurs inconnues avant toute modification irréversible.
- Un plan d’implémentation : commandes de transition, permissions, historique, notifications après commit, filtres et libellés des écrans concernés.
- Des critères de validation couvrant chaque transition valide, refusant les transitions illégales, les répétitions d’action, les transitions sans rôle et les valeurs héritées; la validation doit confirmer qu’aucun état n’est orphelin ou sans prochaine étape définie.

## Points à confirmer avant de coder

- Garder les statuts propres à chaque modèle avec une convention commune (recommandé), ou chercher une taxonomie partagée de phases malgré les domaines différents?
- Pour une candidature retenue, veut-on conserver un dossier de candidature séparé relié explicitement à l’invitation/collaboration, ou considérer la candidature terminée dès que l’invitation est créée?
- Pour les adhésions, une expiration doit-elle rester une condition calculée sur une adhésion `VALIDE`, ou devenir une transition enregistrée avec relance/réactivation explicites?
- Pour Finance, une transaction validée reste-t-elle immuable et toute correction passe-t-elle par un ajustement/contrepassation lié à l’originale?
