# Journal de décisions

> Profil : Architecte applicatif. Régime : journal (ajout seul, jamais réécrit).

Une entrée par décision : date, décision, raison en une ligne, renvoi vers l'ADR ou le document concerné. Une décision consignée après coup porte sa date réelle et la mention « consignée le » suivi de la date. Une décision renversée donne une nouvelle entrée, pas une modification de l'ancienne. Une décision qui engage l'architecture est remontée en ADR.

Les décisions déjà portées par un document du projet restent dans ce document (docs/conception/, TODO.md, docs/audit/suivi-ecarts-restants.md) et ne sont pas recopiées ici.

## Entrées
- 2026-12-10 : adoption du squelette de documentation du skill en niveau léger, par ajouts seulement (CLAUDE.md, rules/CONVENTIONS.md, ce journal, JOURNAL_INCIDENTS.md) ; aucun fichier existant déplacé ; TODO.md tient le rôle de ROADMAP. Raison : retrouver le fil entre les sessions sans casser les liens ni les habitudes. Consignée le 2026-12-10, à vérifier par le propriétaire.
- 2026-12-10 : tri de TODO.md ; les lots terminés (13 à 17, 20, 25, 26) vont dans [docs/archive/lots-livres.md](archive/lots-livres.md) (figé, sans autorité), TODO.md ne garde que le reste à faire. Raison : un suivi lisible pour faire évoluer le projet. Consignée le 2026-12-10.
- 2026-12-10 : la revue visuelle sur téléphone ne concerne que le site public et les espaces pourvoyeur et membre-consultant, pas l'administration (lot 15 clos). Détail : archive, lot 15.
- 2026-12-10 : une vidéo est d'abord un lien (YouTube, Vimeo, Drive) ; le fichier téléversé reste exceptionnel et son traitement est à simplifier plutôt qu'à enrichir. Un clip n'est jamais lu ni chargé automatiquement dans une carte. Voir [suivi des écarts](audit/suivi-ecarts-restants.md), section Vidéos.
- 2026-12-10 : pas de cache de pages ni de réglage Apache tant que le trafic reste faible et que les pages se calculent en moins de 300 ms ; mesurer avant de rouvrir. Détail : archive, lot 25.
- 2026-12-10 : la lettre d'information n'a plus de confirmation par e-mail (l'inscription est immédiate). Les nouvelles publications datées du 15/12/2026 ou après sont annoncées une seule fois, 30 minutes après la dernière (regroupement), par une commande planifiée toutes les 15 minutes ; rien d'avant le 15/12/2026 n'est jamais annoncé automatiquement. Le Bureau peut mettre en avant tout contenu public, même ancien. Raison : informer vite sans renvoyer l'ancien contenu. Voir [cron.md](deploy/cron.md).
- 2026-12-10 : les messages du formulaire de contact sont enregistrés pour le Bureau (« Messages reçus », suivi Nouveau, Lu, Répondu) ; on y répond par e-mail hors de l'application, la boîte contact@ n'est pas lue par l'application. Un spam bloque l'adresse de l'expéditeur (annulable), il n'est pas supprimé. Raison : ne perdre aucune personne, sans messagerie à entretenir.
- 2026-12-10 : les adresses des seeds (@amee.com) ne sont pas remplacées ; le seed des membres du Bureau exige --confirmer-production et le rapport de base signale les comptes restés en @amee.com. Raison : les seeds ne servent qu'aux tests, les vrais membres ont leurs comptes.
- 2026-12-10 : tout titre écrit entièrement en majuscules est remis en « première lettre seulement » à l'enregistrement (sigles et noms propres conservés), et les lettres « en gras » copiées d'un réseau social sont remises en lettres ordinaires. Raison : lisibilité et police du site.
- 2026-12-10 : la FAQ se gère dans le backoffice et ne s'affiche que dans l'aide rapide (bouton « ? »), plus sur la page Contact. Raison : éviter le doublon.
- 2026-12-10 : les tests utilisent un hachage de mot de passe rapide (la production garde celui de Django) ; la suite complète passe de 9 minutes à moins d'une minute.
