"""Calcul des ambiances d'un anime à partir de ses genres et tags AniList.

AniList donne une vingtaine de genres et des centaines de tags. Chaque tag a un rang de 0 à 100 :
à quel point il décrit l'anime selon les votes. Un tag qui apparaît avec un rang faible
compte peu, d'où les seuils.

Une règle par ambiance, écrite comme une condition lisible : la modifier ici, puis relancer
outils/apercu_ambiances.py pour juger le résultat.
"""

# Genres qui empêchent un anime d'être « Détente » même s'il est aussi Slice of Life.
GENRES_PAS_DETENTE = {"Drama", "Action", "Thriller", "Horror", "Psychological", "Mystery"}


class Anime:
    """Petite enveloppe pour écrire les règles simplement."""

    def __init__(self, genres, tags):
        self.genres = set(genres)
        self.tags = tags  # dict nom -> rang

    def genre(self, *noms):
        """Vrai si l'anime a au moins un de ces genres."""
        return bool(self.genres & set(noms))

    def tag(self, *noms, seuil=70):
        """Vrai si l'anime a au moins un de ces tags avec un rang >= seuil."""
        return any(self.tags.get(n, 0) >= seuil for n in noms)


def detente(a):
    # Feel-good assumé, ou tranche de vie légère sans drame ni action.
    return a.tag("Iyashikei", "Cute Girls Doing Cute Things", "Cute Boys Doing Cute Things", seuil=60) or (
        a.genre("Slice of Life") and not (a.genres & GENRES_PAS_DETENTE) and not a.genre("Ecchi")
    )


def emouvant(a):
    # Un drame qui touche : deuil, famille, passage à l'âge adulte…
    sujets = ("Tragedy", "Coming of Age", "Family Life", "Parenthood", "Found Family",
              "Disability", "Rehabilitation", "Unrequited Love", "Afterlife", "Suicide")
    # Les shōnen d'action ont souvent le tag « Tragedy » sans être des drames émouvants : exclus.
    action_pure = a.genre("Action") and not a.genre("Slice of Life", "Romance")
    return (a.genre("Drama") and a.tag(*sujets, seuil=65)
            and not a.genre("Horror") and not action_pure)


def sombre(a):
    return a.genre("Horror") or a.tag(
        "Gore", "Dystopian", "Body Horror", "Cosmic Horror", "Torture",
        "Death Game", "Human Experimentation", "Cannibalism", "Noir", seuil=75
    ) or (a.genre("Psychological") and a.genre("Drama", "Thriller"))


def drole(a):
    # Comédie, sauf quand elle n'est qu'une touche dans un récit d'horreur ou psychologique.
    return a.tag("Parody", "Satire", "Slapstick", "Surreal Comedy", seuil=60) or (
        a.genre("Comedy") and not a.genre("Horror", "Psychological")
    )


def epique(a):
    # Grandes batailles, guerres, pouvoirs, aventure à grande échelle.
    return a.tag(
        "War", "Super Power", "Martial Arts", "Swordplay", "Mythology", "Space Opera", "Military",
        "Battle Royale", "Super Robot", "Real Robot", "Cultivation", "Kingdom Management", seuil=70
    ) or a.genres >= {"Action", "Adventure"}


def tension(a):
    # Suspense : enquête, survie, complot, course contre la montre.
    # Les tags seuls ne suffisent pas pour une comédie (SPY x FAMILY n'est pas un thriller).
    return a.genre("Thriller") or (not a.genre("Comedy") and a.tag(
        "Survival", "Death Game", "Conspiracy", "Crime", "Espionage", "Detective", "Fugitive",
        "Terrorism", "Time Loop", seuil=75
    )) or (a.genre("Mystery") and a.genre("Psychological", "Horror"))


AMBIANCES = {
    "Détente": detente,
    "Émouvant": emouvant,
    "Sombre": sombre,
    "Drôle": drole,
    "Épique": epique,
    "Tension": tension,
}


def ambiances(genres, tags):
    """Renvoie la liste des ambiances d'un anime (`tags` : dict nom -> rang)."""
    anime = Anime(genres, tags)
    return [nom for nom, regle in AMBIANCES.items() if regle(anime)]
