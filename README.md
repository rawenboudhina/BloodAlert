# BloodAlert — régulation concurrente des demandes de sang

Projet « Systèmes parallèles et distribués » (ISAMM). Python 3.10+, aucune bibliothèque externe.

## Lancer
    python main.py                       # serveur + interface (Tkinter)
    python hopitaux.py                   # (2e terminal) 3 hôpitaux = 3 processus qui envoient des demandes
    python -m unittest discover -s tests -v   # tous les tests
    python -m tests.test_stock           # un seul fichier de test (idem test_file, test_transport, test_reseau, test_hopitaux)

Si le port 50000 est occupé : modifier `PORT` dans `config.py`.

## Problème
Plusieurs hôpitaux peuvent demander du sang simultanément. Le serveur doit protéger le stock,
traiter les urgences en priorité et respecter la limite des deux véhicules.
Le stock initial de 100 poches est fictif. Les groupes rares sont moins représentés pour faciliter la démonstration.
**Les hôpitaux, demandes et livraisons sont simulés. Aucun usage médical.**

## Architecture
    main.py                    démarre le serveur puis l'interface
    config.py                  adresse, port, véhicules, stock initial
    network/   protocole.py    envoyer / recevoir un message JSON (1 ligne)
               client.py       côté hôpital : requete()
               serveur.py      accept(), 1 thread par connexion, thread régulateur
    services/  stock.py        Lock
               file_urgences.py Condition
               transport.py    Semaphore
    interface/ fenetre.py      une seule fenêtre Tkinter
    hopitaux.py                hôpitaux = processus indépendants (clients TCP)
    tests/     un fichier par technique

Parcours d'une demande : hôpital -> TCP -> thread de connexion -> **file prioritaire** -> thread régulateur
(attend une demande sans la retirer, attend un **véhicule**, prend la plus urgente, **réserve** dans le stock) -> thread de livraison -> LIVREE.

## Défendre chaque technique
| Technique | Problème résolu | Lien avec le cours |
|---|---|---|
| Sockets TCP | Hôpitaux et serveur communiquent par le réseau, de façon fiable et ordonnée | TD2 exercice 1 |
| 1 thread par connexion | Plusieurs hôpitaux écrivent en même temps ; attente réseau (I/O) et stock partagé en mémoire | Chap. 1, chap. 3 (threads pour l'I/O) |
| Lock (`stock.py`) | Tester puis retirer doit être indivisible, sinon la même poche est donnée deux fois. `test_stock` le prouve : sans Lock, 20 réservations pour 1 poche | TD1 ex. 1 (compte bancaire) |
| Condition (`file_urgences.py`) | Le régulateur dort sur une file vide et se réveille à l'arrivée d'une demande (`wait` / `notify`), sans boucle active | Chap. 1, producteur/consommateur |
| Semaphore (`transport.py`) | 2 véhicules partagés : jamais plus de 2 livraisons à la fois | TD1 ex. 2 (parking) |
| Processus (`hopitaux.py`) | Chaque hôpital est un programme indépendant ; seule la connexion TCP les relie au serveur | Chap. 1 : processus, mémoire non partagée |

**Où sont les processus, et pourquoi seulement là ?** Le serveur reste en **threads** : il attend le réseau et le trajet
simulé (I/O-bound), et le stock et la file sont partagés en mémoire. Les **hôpitaux**, eux, peuvent être de vrais
processus (`hopitaux.py`, `multiprocessing.Process`, démarrage `spawn`) : un processus a sa propre mémoire, il communique
donc avec le serveur **uniquement par TCP**, comme des machines distinctes. Le gain est le réalisme et l'isolation
(un hôpital qui plante n'arrête pas les autres), pas la vitesse. Il n'y a aucun calcul lourd à répartir (pas de `Pool`),
et le stock ne passe jamais dans un processus (il faudrait `Manager`, sans gain).
**Pourquoi pas asyncio ?** Le stock et la file sont partagés entre threads, et le cours montre les threads pour ce cas.

## Limites assumées
- Une demande qui dépasse le stock du groupe exact est refusée (pas de substitution de groupe, pas d'attente).
- Les données sont en mémoire et repartent de zéro au redémarrage.
- La priorité s'applique aux demandes présentes dans la file : une livraison en cours n'est pas interrompue.
- L'interface fait de courtes requêtes TCP locales (timeout 3 s) dans le thread Tkinter.
- Les hôpitaux-processus tournent sur la même machine (127.0.0.1) : changer `ADRESSE` dans `config.py` suffirait pour une autre machine, mais cela n'a pas été testé.
- Famine possible : une demande normale peut attendre longtemps si des urgences arrivent sans cesse.

## Corrections V3 finale
- La Condition attend une demande avant de prendre un jeton véhicule. Le verrou de la Condition est libéré avant acquire().
- La demande reste dans la file pendant l'attente du véhicule : une nouvelle urgence peut passer avant elle.
- Le consommateur acquiert le jeton, le livreur le rend dans finally ; en cas de refus le consommateur le rend.
- À la fermeture, le serveur cesse d'accepter des connexions, termine les requêtes acceptées, ferme la file, traite les demandes restantes et attend les livraisons (join). La fenêtre peut donc disparaître avant la fin du programme.
- Deux tests supplémentaires vérifient la priorité lorsque les véhicules sont indisponibles et l'arrêt avec file vide.

## Version finale
- Ajout de `hopitaux.py` (hôpitaux = processus) et de `tests/test_hopitaux.py` : 15 tests, tous réussis (voir `RESULTATS_TESTS.txt`).
- Nettoyage des commentaires de `protocole.py` et `client.py` ; `arreter()` ne plante plus si `demarrer()` n'a pas été appelé.
