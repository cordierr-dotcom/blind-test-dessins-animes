# Blind test des dessins animés

Jeu audio pour enfants. Les chansons sont les extraits officiels de 30 secondes d’Apple Music, lus depuis les serveurs d’Apple : aucun morceau n’est stocké ici.

## Mode voiture

L’extrait passe en entier. Si quelqu’un donne le nom du dessin animé, la musique s’arrête et l’animateur félicite. Sinon, il propose trois réponses à l’oral.

On peut répondre à la voix, ou dire « chanson suivante », « précédente », « indice », « répète », « pause » et « reprends ». Les boutons du volant et « Dis Siri, chanson suivante » passent par les commandes multimédias du téléphone.

## Fichiers

- `index.html` : le jeu
- `catalogue.js` : les dessins animés et leurs chansons
- `repliques.js` : tout ce que dit l’animateur
- `voix/` : l’enregistrement de chaque phrase, fait par `outils/voix.py` avec Qwen3-TTS (licence Apache 2.0). La voix est inventée : elle n’imite personne.
