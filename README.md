# 📡 minitalk · Une conversation bit par bit

**42 · Tronc commun · C · Validé à 125 % le 16 juin 2021**

Le défi de 2021 était de transmettre une chaîne entre deux processus avec
deux signaux Unix. Pour envoyer la lettre `A`, le client extrait les bits
de l’octet 65, du plus fort au plus faible. Le serveur lit ainsi `01000001`
et reconstruit la lettre avec des décalages binaires.

```text
Client                         Serveur
  ├──── SIGUSR1 (bit 0) ─────────►│
  │◄─── SIGUSR1 (reçu) ──────────┤
  ├──── SIGUSR2 (bit 1) ─────────►│
  │◄─── SIGUSR1 (reçu) ──────────┤
  │       … six autres bits …    │ → affiche A
```

[Voir la vidéo du projet](https://youtu.be/oT4pgwY3l5U) · [Installation Windows](WINDOWS.md)

![Terminaux du client et du serveur lors de la correction](./clientserver.png)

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

## Que se passe-t-il si un client se fige ?

Un client envoie un bit puis reste suspendu. Son PID existe toujours.
Auparavant, le serveur refusait indéfiniment les autres clients dans ce cas.

```diff
- if (g_receiver.sender != 0 && (kill(g_receiver.sender, 0) == 0
-         || errno != ESRCH))
+ if (g_receiver.sender != 0 && (elapsed < TIMEOUT_SECONDS
+         || (elapsed == TIMEOUT_SECONDS
+             && now.tv_nsec < g_receiver.nanos))
+     && (kill(g_receiver.sender, 0) == 0 || errno != ESRCH))
      return (0);
```

Le [récepteur](minitalk/server_signals.c) mesure désormais le temps depuis
le dernier bit accepté. Après quatre secondes de silence, un autre client
peut prendre la main. Le serveur efface les bits de l’octet incomplet.
Il accepte aussi immédiatement un remplaçant si le premier processus a
disparu. Les octets déjà imprimés restent visibles.

Le [client](minitalk/client_signals.c) compare aussi les nanosecondes.
Entre 10,9 s et 14,0 s, seulement 3,1 s se sont écoulées. Comparer les
secondes seules pouvait interrompre l’attente presque une seconde trop tôt.

Si le lecteur d’un tube ferme sa sortie, le serveur traite l’erreur
d’écriture, prévient le client par `SIGUSR2` et quitte avec le code 1.

## 🧪 Vérifier la transmission

Depuis la racine, avec un compilateur C, Make et Python 3, exécute ces commandes.

```sh
make -C minitalk test
make -C minitalk fclean
```

- Le [testeur C](tests/decoder.c) injecte chaque octet directement dans
  le décodeur, y compris le zéro qui marque la fin du message.
- Le [testeur Python](tests/test_delivery.py) lance les processus et compare
  les octets reçus aux 255 valeurs non nulles. Il couvre aussi l’UTF-8,
  les arguments invalides, les interruptions, la concurrence et les tubes fermés.

**Limite observée lors d’une suspension de 60 ms.** Sous Linux, le transfert
a repris. Sous macOS, le premier signal est resté sans confirmation, le client
a renvoyé une erreur et le serveur a reçu le message suivant intact. Renvoyer
automatiquement un bit sans confirmation risquerait de le compter deux fois.

Les workflows macOS, Linux et [Windows via WSL 2](WINDOWS.md) se lancent
manuellement. La Norminette v3 contrôle les sources du jeu de tests C et
des exécutables. Ses remarques sur les variables globales concernent les
états partagés entre les gestionnaires de signaux et la boucle principale.
