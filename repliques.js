// Tout ce que dit l'animateur. Chaque phrase a son enregistrement dans voix/<fiche(phrase)>.mp3.
// Après une modification ici ou dans catalogue.js, relancer outils/voix.py pour enregistrer les nouvelles phrases.
const REP = {
  hello: ["Ouvre grand tes oreilles, et dis-moi le nom du dessin animé. C'est parti !", "Prêt pour le grand blind test ? Écoute bien la chanson !"],
  intro: ["Attention les oreilles… Musique !", "Allez, on écoute !", "Oh, celle-ci, je l'adore !", "Et voilà la chanson suivante !", "Chut… Écoute bien !"],
  joie: ["Waouh ! Quelle oreille !", "Youpi ! Bien joué !", "Hourra ! C'est gagné !", "Incroyable ! Je saute de joie !", "Oh là là, tu m'épates !", "Ouiii ! C'est ça !"],
  suite: ["Continue comme ça !", "Allez, on en trouve encore une !", "Tu es en pleine forme !", "Rien ne t'arrête !", "On enchaîne !"],
  choix: ["Je t'aide un peu. À ton avis, c'est…", "Alors, tu as une idée ? Est-ce que c'est…", "Je te donne trois réponses. C'est…"],
  non: ["Oh, presque ! Essaie encore.", "Pas tout à fait, mais tu chauffes !", "Non, pas celui-là ! Tu vas y arriver !", "Ouh, elle est coquine, cette chanson ! Essaie encore."],
  reste: ["Il reste…"],
  indice: ["Psst, un petit indice.", "Indice secret, rien que pour toi !"],
  revele: ["Roulement de tambour…", "Et la réponse est…"],
  doux: ["Pas grave, la prochaine est pour toi !", "Elle était difficile, celle-là ! Tu vas te rattraper.", "On la retiendra pour la prochaine fois. Courage !"],
  avant: ["D'accord, on revient en arrière !"],
  passe: ["D'accord, on change !", "Hop, chanson suivante !"],
};
const APPEL = ['Salut', 'Bravo', 'Allez'];
// Prénoms que la voix sait dire. Les autres s'affichent à l'écran sans être prononcés.
const PRENOMS = ['Adam', 'Alice', 'Ambre', 'Anna', 'Anton', 'Arthur', 'Camille', 'Chloé', 'Clément', 'Emma', 'Enzo', 'Ethan', 'Gabriel', 'Gabin', 'Hugo', 'Inès', 'Jade', 'Jules', 'Julia', 'Léa', 'Léo', 'Léon', 'Lina', 'Louis', 'Louise', 'Lucas', 'Maël', 'Malo', 'Manon', 'Martin', 'Mia', 'Nathan', 'Nino', 'Noah', 'Paul', 'Raphaël', 'Rose', 'Sacha', 'Théo', 'Tom', 'Victor', 'Zoé'];
const DIRE = {
  nom: t => `${t.n} ?`, ou: t => `Ou ${t.n} ?`, etait: t => `C'était ${t.n} !`, indice: t => t.c,
  serie: n => `Et de ${n} d'affilée !`, etoiles: n => `Tu as déjà ${n} étoiles !`,
  fin: (n, tot) => n === tot ? 'Toutes les étoiles ! Tu as tout trouvé !' : n ? `${n} étoile${n > 1 ? 's' : ''} ! Bravo !` : 'Bien joué ! On rejoue ?',
};
const simple = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/œ/g, 'oe').replace(/[^a-z0-9]+/g, ' ').trim();
const fiche = s => simple(s).replace(/ /g, '-').slice(0, 70);
const toutesLesPhrases = tracks => [...new Set([
  ...Object.values(REP).flat(), ...APPEL.flatMap(a => [`${a} !`, ...PRENOMS.map(p => `${a} ${p} !`)]),
  ...tracks.flatMap(t => [DIRE.nom(t), DIRE.ou(t), DIRE.etait(t), DIRE.indice(t)]),
  ...Array.from({ length: 8 }, (_, i) => DIRE.serie(i + 3)), ...Array.from({ length: 10 }, (_, i) => DIRE.etoiles(i * 5 + 5)),
  ...Array.from({ length: 9 }, (_, i) => DIRE.fin(i, 8)), DIRE.fin(1, 1),
])];
