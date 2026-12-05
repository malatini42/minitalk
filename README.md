# 📡 minitalk — transmettre un message avec des signaux

> Deux processus, un PID et des bits envoyés avec `SIGUSR1` et `SIGUSR2`.

![Schéma client-serveur de minitalk](./clientserver.png)

## 🎯 Le défi

Le serveur affiche son PID et attend les signaux du client. Le client transforme chaque caractère en bits et les envoie au processus indiqué. Le serveur reconstruit les octets au fil des signaux.

C’est un petit projet qui rend concret le fonctionnement des signaux Unix et le codage binaire. La version obligatoire transmet le texte; les fichiers bonus proposent une variante client/serveur distincte.

## 🧠 Notions travaillées

- processus et PID;
- gestion des signaux `SIGUSR1` / `SIGUSR2`;
- représentation binaire des caractères;
- synchronisation et limites d’un protocole très minimal.

## 🛠️ Compiler et essayer

Dans un premier terminal :

```sh
cd minitalk
make
./server
```

Le serveur affiche son PID. Dans un second terminal :

```sh
cd minitalk
./client <PID_DU_SERVEUR> "Bonjour 42 !"
```

Pour compiler la variante bonus : `make bonus`. Elle produit `bonus/server_bonus` et `bonus/client_bonus`.

## 📅 Repère historique

Projet réalisé en **2021** et validé le **16 juin 2021**; le README d’origine indique **125 %**. Cette validation correspond à la version et au barème du cursus à cette date.
