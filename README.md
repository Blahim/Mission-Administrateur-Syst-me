# Mission-Administrateur-Syst-me

## Description

Ce projet est une boîte à outils complète d'administration système conçue pour aider les administrateurs à surveiller et gérer efficacement leurs systèmes. Il se compose de deux composants principaux :

1. **Outil CLI (admin_tool.py)** : Une interface en ligne de commande qui fournit des modules pour les informations système, la surveillance des performances, la gestion des utilisateurs, les sauvegardes et les vérifications de sécurité.

2. **Application GUI (admin_gui.py)** : Une interface graphique construite avec CustomTkinter qui offre une surveillance en temps réel, la gestion des utilisateurs, les fonctionnalités de sauvegarde et les panneaux de sécurité.

La boîte à outils est multiplateforme, prenant en charge Windows, Linux et macOS, et utilise psutil pour la collecte de données système.

## Fonctionnalités

- Informations système : Détails OS, uptime, informations réseau, environnement Python
- Surveillance des performances : CPU, RAM, utilisation disque, I/O réseau, processus principaux
- Gestion des utilisateurs : Lister, vérifier, ajouter, supprimer des utilisateurs
- Sauvegarde et restauration : Créer des sauvegardes compressées, restaurer à partir d'archives
- Sécurité : Sessions actives, connexions réseau, tentatives de connexion échouées, processus suspects

## Dépendances

- Python 3
- psutil
- CustomTkinter (pour l'interface graphique)
- matplotlib (pour les graphiques GUI)

## Installation

1. Installez les paquets requis :
   ```
   pip install psutil customtkinter matplotlib
   ```

2. Lancez l'outil CLI :
   ```
   python admin_tool.py <module>
   ```

3. Lancez l'interface graphique :
   ```
   python admin_gui.py
   ```

## Modules disponibles (CLI)

- system : Informations système
- monitor : Surveillance des performances
- users : Gestion des utilisateurs
- backup : Sauvegarde et restauration
- security : Vérifications de sécurité