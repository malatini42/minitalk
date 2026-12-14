# minitalk 📚

minitalk - 2021 (Common Core)

- Actual Status : finished.
- Result : 125% (validated 06/16/2021)

[Watch](https://youtu.be/oT4pgwY3l5U)

![Alt text](/clientserver.png?raw=true 'Correction')

## Échanger un message

```sh
make -C minitalk all bonus
./minitalk/server
```

Dans un deuxième terminal, remplacez 12345 par le PID annoncé par ce serveur.

```sh
./minitalk/client 12345 "Bonjour 42 🙂"
```

Le serveur standard affiche le message et reste disponible. Les exécutables
`minitalk/bonus/client_bonus` et `minitalk/bonus/server_bonus` gardent la
confirmation « C'est la fin. » en fin de message, puis le serveur bonus quitte.

## Pourquoi attendre une confirmation ?

Avant, le client envoyait un nouveau bit après une pause de 100 µs. Les signaux
POSIX ordinaires ne sont pas mis en file un par un. Un serveur occupé pouvait
donc recevoir moins de bits que prévu, même lorsque le client se terminait
avec un code de succès.

```diff
- kill(pid, sig);
- usleep(100);
+ if (kill(pid, sig) == -1 || wait_for_ack() != SIGUSR1)
+     return (0);
```

Le client attend la confirmation du serveur avant d’envoyer le bit suivant.
L’identifiant transmis par `sigaction` permet de reconnaître le bon émetteur.
Un serveur déjà occupé refuse un deuxième client pour éviter de mélanger les
octets. Si le serveur ne peut pas confirmer un bit, le client termine avec
une erreur après une attente bornée avec l’horloge monotone de POSIX,
même si l’ordonnanceur ralentit les appels à usleep. Les octets déjà affichés
restent visibles.
Le serveur dort entre les signaux et n’occupe plus un cœur au repos.

Le serveur envoie la confirmation depuis sa boucle après le retour du
gestionnaire. Sur macOS, le noyau XNU peut différer un signal reçu pendant
que ce gestionnaire masque les signaux sans conserver le PID de son émetteur.
Envoyer la confirmation trop tôt permettrait au client d’entrer dans cette
fenêtre. Un signal sans émetteur reconnu n’est pas interprété comme un bit.
[Implémentation de la livraison des signaux dans XNU](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/kern_sig.c#L2247-L2253)

Lancez `make -C minitalk test` avec Python 3 pour vérifier l’UTF-8, les octets
bruts, la confirmation finale, le refus d’un second émetteur et l’arrêt propre
du client lorsqu’un serveur de test est suspendu. GitHub exécute cette même
commande sur macOS, Ubuntu et Windows avec WSL.

## Windows

Use [WSL 2 with Ubuntu 24.04](WINDOWS.md) to build and run this POSIX project on Windows.
