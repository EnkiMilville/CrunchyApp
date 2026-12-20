// Tirage au sort d'un anime du catalogue selon des critères tous facultatifs.

const AMBIANCES = ["Détente", "Émouvant", "Sombre", "Drôle", "Épique", "Tension"];
const CLE_ECARTES = "crunchyapp.ecartes"; // déjà vus / pas intéressé (stockage local)
const CLE_PLUS_TARD = "crunchyapp.plus_tard"; // intéressé, à voir plus tard

let catalogue = [];
let actuel = null; // anime affiché
// Liens des animes déjà montrés pour les critères en cours : « Un autre » ne les repropose
// qu'une fois le tour fait. Vidé à chaque changement de critère.
let montres = new Set();
const choix = { ambiances: new Set(), genres: new Set(), format: "", noteMin: 0 };

const $ = (id) => document.getElementById(id);

// --- Listes gardées sur l'appareil : écartés et à voir plus tard ---
// Chaque liste : { lien: { titre, raison } }. Un anime est dans une seule liste à la fois,
// et les animes des deux listes ne sont plus tirés au sort.

function lireListe(cle) {
  return JSON.parse(localStorage.getItem(cle) || "{}");
}

function ecrireListe(cle, liste) {
  localStorage.setItem(cle, JSON.stringify(liste));
  afficherListes();
  majCompte();
}

// Range l'anime dans la liste `cle` et le retire de l'autre.
function ranger(anime, cle, raison) {
  for (const autre of [CLE_ECARTES, CLE_PLUS_TARD]) {
    const liste = lireListe(autre);
    delete liste[anime.lien];
    if (autre === cle) liste[anime.lien] = { titre: anime.titre, raison };
    ecrireListe(autre, liste);
  }
}

function retirer(cle, lien) {
  const liste = lireListe(cle);
  delete liste[lien];
  ecrireListe(cle, liste);
}

function bouton(texte, action) {
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = texte;
  b.onclick = action;
  return b;
}

function afficherListes() {
  const ecartes = lireListe(CLE_ECARTES);
  const plusTard = lireListe(CLE_PLUS_TARD);
  const tries = (liste) => Object.keys(liste).sort((a, b) => liste[a].titre.localeCompare(liste[b].titre));

  $("nb-ecartes").textContent = tries(ecartes).length;
  $("liste-ecartes").replaceChildren(
    ...tries(ecartes).map((lien) => {
      const li = document.createElement("li");
      li.textContent = `${ecartes[lien].titre} — ${ecartes[lien].raison}`;
      li.append(bouton("Remettre", () => retirer(CLE_ECARTES, lien)));
      return li;
    })
  );

  $("nb-plus-tard").textContent = tries(plusTard).length;
  $("liste-plus-tard").replaceChildren(
    ...tries(plusTard).map((lien) => {
      const li = document.createElement("li");
      const a = document.createElement("a");
      a.href = lien;
      a.target = "_blank";
      a.rel = "noopener";
      a.textContent = plusTard[lien].titre;
      li.append(
        a,
        bouton("Vu", () => ranger({ lien, titre: plusTard[lien].titre }, CLE_ECARTES, "déjà vu")),
        bouton("Retirer", () => retirer(CLE_PLUS_TARD, lien))
      );
      return li;
    })
  );
}

// --- Filtrage et tirage ---

function correspond(anime) {
  if (choix.format && anime.type !== choix.format) return false;
  // Une note minimale exige une note connue.
  if (choix.noteMin && (anime.note == null || anime.note < choix.noteMin)) return false;
  for (const g of choix.genres) if (!anime.genres.includes(g)) return false;
  for (const a of choix.ambiances) if (!anime.ambiances.includes(a)) return false;
  return true;
}

function candidats() {
  const ecartes = lireListe(CLE_ECARTES);
  const plusTard = lireListe(CLE_PLUS_TARD);
  return catalogue.filter((a) => !ecartes[a.lien] && !plusTard[a.lien] && correspond(a));
}

function majCompte() {
  const n = candidats().length;
  $("compte").textContent = `${n} anime${n > 1 ? "s" : ""} possible${n > 1 ? "s" : ""}`;
}

function tirer() {
  const tous = candidats();
  $("aucun").hidden = tous.length > 0;
  $("resultat").hidden = tous.length === 0;
  if (!tous.length) return;
  let liste = tous.filter((a) => !montres.has(a.lien));
  if (!liste.length) {
    // Tour terminé : on recommence, sans reproposer tout de suite celui affiché.
    montres = new Set();
    liste = tous.length > 1 ? tous.filter((a) => a !== actuel) : tous;
  }
  actuel = liste[Math.floor(Math.random() * liste.length)];
  montres.add(actuel.lien);
  afficher(actuel);
}

// Appelé à chaque changement de critère.
function criteresChanges() {
  montres = new Set();
  majCompte();
}

function etiquette(texte, classe = "") {
  const span = document.createElement("span");
  span.className = `etiquette ${classe}`;
  span.textContent = texte;
  return span;
}

function afficher(anime) {
  $("r-affiche").src = anime.affiche || "";
  $("r-titre").textContent = anime.titre;
  const details = [anime.type === "film" ? "Film" : "Série"];
  if (anime.annee) details.push(anime.annee);
  if (anime.note != null) details.push(`${(anime.note / 10).toFixed(1).replace(".", ",")} / 10`);
  $("r-details").textContent = details.join(" · ");
  $("r-etiquettes").replaceChildren(
    ...anime.ambiances.map((a) => etiquette(a, "ambiance")),
    ...anime.genres.map((g) => etiquette(g))
  );
  $("r-description").textContent = anime.description || "Pas de description.";
  $("r-lien").href = anime.lien;
}

// --- Critères ---

function creerPuces(conteneur, valeurs, ensemble) {
  for (const valeur of valeurs) {
    const bouton = document.createElement("button");
    bouton.type = "button";
    bouton.textContent = valeur;
    bouton.onclick = () => {
      ensemble.has(valeur) ? ensemble.delete(valeur) : ensemble.add(valeur);
      bouton.classList.toggle("choisi");
      criteresChanges();
    };
    conteneur.append(bouton);
  }
}

function brancherCriteres() {
  creerPuces($("ambiances"), AMBIANCES, choix.ambiances);
  const genres = [...new Set(catalogue.flatMap((a) => a.genres))].sort((a, b) => a.localeCompare(b));
  creerPuces($("genres"), genres, choix.genres);

  for (const bouton of $("formats").querySelectorAll("button")) {
    bouton.onclick = () => {
      $("formats").querySelector(".choisi").classList.remove("choisi");
      bouton.classList.add("choisi");
      choix.format = bouton.dataset.format;
      criteresChanges();
    };
  }

  $("note").oninput = () => {
    choix.noteMin = Number($("note").value);
    $("note-texte").textContent = choix.noteMin
      ? `${(choix.noteMin / 10).toFixed(1).replace(".", ",")} / 10`
      : "aucune";
    criteresChanges();
  };

  $("tirer").onclick = tirer;
  $("autre").onclick = tirer;
  $("plus-tard").onclick = () => { ranger(actuel, CLE_PLUS_TARD, "plus tard"); tirer(); };
  $("deja-vu").onclick = () => { ranger(actuel, CLE_ECARTES, "déjà vu"); tirer(); };
  $("pas-interesse").onclick = () => { ranger(actuel, CLE_ECARTES, "pas intéressé"); tirer(); };
}

// --- Démarrage ---

async function demarrer() {
  try {
    const reponse = await fetch("catalogue.json");
    const donnees = await reponse.json();
    catalogue = donnees.animes;
    $("pied").textContent = `Catalogue Crunchyroll France : ${catalogue.length} animes, mis à jour le ${donnees.mise_a_jour}.`;
  } catch (erreur) {
    $("pied").textContent = "Impossible de lire catalogue.json (la page doit être servie par un serveur, pas ouverte en fichier).";
    return;
  }
  brancherCriteres();
  afficherListes();
  majCompte();
}

demarrer();

// Installation sur l'écran d'accueil et fonctionnement hors ligne (voir sw.js).
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
