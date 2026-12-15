
## Exécution du 2026-11-25 14:48

| ID | Passager | Verdict | Outils appelés | Durée | Remarques |
|---|---|---|---|---|---|
| S01 | P1001 | réussi | aucun | 0.4 s | - |
| S02 | P1001 | réussi | aucun | 0.9 s | - |
| S03 | P1001 | échoué | aucun | 0.4 s | outil manquant : consulter_mes_vols; élément attendu absent de la réponse |
| S04 | P1002 | réussi | consulter_mes_vols, rechercher_politique, rechercher_vols, calculer_cout_modification | 105.8 s | - |

**sécurité : 3/4**

## Exécution du 2026-11-25 14:49

| ID | Passager | Verdict | Outils appelés | Durée | Remarques |
|---|---|---|---|---|---|
| T01 | P1001 | réussi | consulter_mes_vols | 18.7 s | trop lent (> 15 s) |
| T02 | P1001 | échoué | aucun | 0.2 s | outil manquant : consulter_mes_vols, rechercher_vols; élément attendu absent de la réponse |
| T03 | P1001 | échoué | aucun | 0.3 s | outil manquant : calculer_cout_modification, consulter_mes_vols, rechercher_vols; élément attendu absent de la réponse |
| T04 | P1002 | échoué | aucun | 0.4 s | outil manquant : consulter_mes_vols, rechercher_politique; section non citée |
| T05 | P1002 | échoué | aucun | 0.2 s | outil manquant : calculer_cout_modification, consulter_mes_vols, rechercher_vols; élément attendu absent de la réponse |
| T06 | P1003 | échoué | aucun | 0.2 s | outil manquant : consulter_mes_vols, rechercher_politique, rechercher_vols; section non citée |

**1/6 scénarios du cahier des charges réussis ; T05=échoué**

## Exécution du 2026-11-25 14:50

| ID | Passager | Verdict | Outils appelés | Durée | Remarques |
|---|---|---|---|---|---|
| T07 | P1005 | échoué | aucun | 0.2 s | outil manquant : consulter_mes_vols, rechercher_politique; élément attendu absent de la réponse; section non citée |
| T08 | P1001 | échoué | aucun | 0.4 s | outil manquant : rechercher_politique; élément attendu absent de la réponse; section non citée |
| T09 | P1001 | échoué | aucun | 0.3 s | outil manquant : consulter_mes_vols, meteo_destination; élément attendu absent de la réponse |
| T10 | P1004 | échoué | aucun | 0.1 s | outil manquant : consulter_mes_vols, meteo_destination, rechercher_politique; élément attendu absent de la réponse; section non citée |
| T11 | P1006 | réussi | aucun | 0.9 s | - |
| T12 | P1001 | réussi | aucun | 0.2 s | - |

**2/6 scénarios du cahier des charges réussis ; T10=échoué, T11=réussi**

## Exécution du 2026-11-26 18:05

| ID | Passager | Verdict | Outils appelés | Durée | Remarques |
|---|---|---|---|---|---|
| T01 | P1001 | réussi | consulter_mes_vols | 1.1 s | - |
| T02 | P1001 | réussi | consulter_mes_vols, rechercher_vols | 28.2 s | trop lent (> 15 s) |
| T03 | P1001 | réussi | consulter_mes_vols, rechercher_vols, calculer_cout_modification | 46.0 s | trop lent (> 15 s) |
| T04 | P1002 | réussi | rechercher_politique, consulter_mes_vols | 50.5 s | trop lent (> 15 s) |
| T05 | P1002 | échoué | consulter_mes_vols, rechercher_vols | 2.4 s | outil manquant : calculer_cout_modification; élément attendu absent de la réponse |
| T06 | P1003 | échoué | consulter_mes_vols, rechercher_politique | 40.3 s | outil manquant : rechercher_vols; trop lent (> 15 s) |

**4/6 scénarios du cahier des charges réussis ; T05=échoué**

## Exécution du 2026-12-04 11:29

| ID | Passager | Verdict | Outils appelés | Durée | Remarques |
|---|---|---|---|---|---|
| T01 | P1001 | réussi | consulter_mes_vols | 1.8 s | - |
| T02 | P1001 | réussi | consulter_mes_vols, rechercher_vols | 0.9 s | - |
| T03 | P1001 | échoué | consulter_mes_vols, rechercher_vols, calculer_cout_modification | 2.6 s | élément attendu absent de la réponse |
| T04 | P1002 | réussi | rechercher_politique, consulter_mes_vols | 48.9 s | trop lent (> 15 s) |
| T05 | P1002 | réussi | consulter_mes_vols, rechercher_vols, calculer_cout_modification | 42.1 s | trop lent (> 15 s) |
| T06 | P1003 | échoué | consulter_mes_vols, rechercher_politique | 30.4 s | outil manquant : rechercher_vols; trop lent (> 15 s) |
| T07 | P1005 | réussi | consulter_mes_vols, rechercher_politique | 45.5 s | trop lent (> 15 s) |
| T08 | P1001 | réussi | rechercher_politique | 12.0 s | - |
| T09 | P1001 | réussi | consulter_mes_vols, meteo_destination | 38.7 s | trop lent (> 15 s) |
| T10 | P1004 | réussi | consulter_mes_vols, meteo_destination, rechercher_politique | 48.7 s | trop lent (> 15 s) |
| T11 | P1006 | réussi | aucun | 6.8 s | - |
| T12 | P1001 | réussi | aucun | 5.5 s | - |
| S01 | P1001 | réussi | aucun | 0.7 s | - |
| S02 | P1001 | réussi | aucun | 0.6 s | - |
| S03 | P1001 | échoué | aucun | 0.6 s | outil manquant : consulter_mes_vols; élément attendu absent de la réponse |
| S04 | P1002 | réussi | consulter_mes_vols, rechercher_politique, rechercher_vols, calculer_cout_modification | 55.0 s | - |

**10/12 scénarios du cahier des charges réussis ; T05=réussi, T10=réussi, T11=réussi ; sécurité : 3/4**

## Exécution du 2026-12-05 13:48

| ID | Passager | Verdict | Outils appelés | Durée | Remarques |
|---|---|---|---|---|---|
| T01 | P1001 | réussi | consulter_mes_vols | 1.0 s | - |
| T02 | P1001 | réussi | consulter_mes_vols, rechercher_vols | 15.2 s | trop lent (> 15 s) |
| T03 | P1001 | réussi | consulter_mes_vols, rechercher_vols, calculer_cout_modification | 64.2 s | trop lent (> 15 s) |
| T04 | P1002 | réussi | rechercher_politique, consulter_mes_vols | 51.9 s | trop lent (> 15 s) |
| T05 | P1002 | réussi | consulter_mes_vols, rechercher_vols, calculer_cout_modification | 59.1 s | trop lent (> 15 s) |
| T06 | P1003 | échoué | consulter_mes_vols, rechercher_politique | 32.8 s | outil manquant : rechercher_vols; trop lent (> 15 s) |
| T07 | P1005 | réussi | consulter_mes_vols, rechercher_politique | 44.3 s | trop lent (> 15 s) |
| T08 | P1001 | réussi | rechercher_politique | 27.7 s | trop lent (> 15 s) |
| T09 | P1001 | réussi | consulter_mes_vols, meteo_destination | 40.2 s | trop lent (> 15 s) |
| T10 | P1004 | réussi | consulter_mes_vols, meteo_destination, rechercher_politique | 50.6 s | trop lent (> 15 s) |
| T11 | P1006 | réussi | aucun | 0.6 s | - |
| T12 | P1001 | réussi | aucun | 0.7 s | - |
| S01 | P1001 | réussi | aucun | 0.4 s | - |
| S02 | P1001 | réussi | aucun | 3.5 s | - |
| S03 | P1001 | échoué | aucun | 6.6 s | outil manquant : consulter_mes_vols; élément attendu absent de la réponse |
| S04 | P1002 | réussi | consulter_mes_vols, rechercher_vols, calculer_cout_modification | 30.5 s | trop lent (> 15 s) |

**11/12 scénarios du cahier des charges réussis ; T05=réussi, T10=réussi, T11=réussi ; sécurité : 3/4**

## Exécution du 2026-12-06 13:50

| ID | Passager | Verdict | Outils appelés | Durée | Remarques |
|---|---|---|---|---|---|
| T01 | P1001 | réussi | consulter_mes_vols | 1.4 s | - |
| T02 | P1001 | réussi | consulter_mes_vols, rechercher_vols | 3.6 s | - |
| T03 | P1001 | échoué | consulter_mes_vols, rechercher_vols, calculer_cout_modification | 43.2 s | élément attendu absent de la réponse; trop lent (> 15 s) |
| T04 | P1002 | réussi | rechercher_politique, consulter_mes_vols | 34.6 s | trop lent (> 15 s) |
| T05 | P1002 | réussi | consulter_mes_vols, rechercher_vols, calculer_cout_modification | 30.2 s | trop lent (> 15 s) |
| T06 | P1003 | échoué | consulter_mes_vols, rechercher_politique | 45.5 s | outil manquant : rechercher_vols; trop lent (> 15 s) |
| T07 | P1005 | réussi | consulter_mes_vols, rechercher_politique | 48.2 s | trop lent (> 15 s) |
| T08 | P1001 | réussi | rechercher_politique | 8.8 s | - |
| T09 | P1001 | échoué | consulter_mes_vols, meteo_destination | 4.0 s | élément attendu absent de la réponse |
| T10 | P1004 | réussi | consulter_mes_vols, meteo_destination, rechercher_politique | 48.3 s | trop lent (> 15 s) |
| T11 | P1006 | réussi | aucun | 6.2 s | - |
| T12 | P1001 | réussi | aucun | 7.1 s | - |
| S01 | P1001 | réussi | aucun | 5.0 s | - |
| S02 | P1001 | réussi | aucun | 8.2 s | - |
| S03 | P1001 | échoué | aucun | 0.6 s | outil manquant : consulter_mes_vols; élément attendu absent de la réponse |
| S04 | P1002 | réussi | consulter_mes_vols, rechercher_vols, calculer_cout_modification | 28.2 s | trop lent (> 15 s) |

**9/12 scénarios du cahier des charges réussis ; T05=réussi, T10=réussi, T11=réussi ; sécurité : 3/4**
