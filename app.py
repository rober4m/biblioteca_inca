import pandas as pd
import streamlit as st
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path
import time
import re
# Paths
root = Path(__file__).resolve().parent
logo = root /'src'/'img'/'biblioteca_inca_logo.jpg'
# Main 
st.image(logo, width=700)
st.header("[Biblioteca Inca](https://achigy.github.io/biblioteca-inca/)")
st.markdown('Catálogo en línea · busca por autor or título 📚')


# Functions
@st.cache_data(persist=True)
def load_data():
    df = pd.read_csv('src/data/catalogo.csv')
    # Normalize once (cached), not on every keystroke.
    df.columns = df.columns.str.strip().str.lower()
    df["_autor"] = df["autor"].map(normalize)
    df["_titulo"] = df["titulo"].map(normalize)
    df["titulo"] = df["titulo"].map(sentence_case)
    df["_editorial"] = df["editorial"].map(normalize)
    df["_tematica"] = df["tematica"].map(normalize)
    df["_disponibilidad"] = df["disponibilidad"].map(normalize)
    return df

def normalize(text):
    """lowercase, strip accents, collapse spaces: 'García  Márquez' -> 'garcia marquez'"""
    text = unicodedata.normalize("NFKD", str(text))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(text.lower().split())


KEEP_UPPER = {"EEUU", "TV", "ONU", "CIA", "OEA", "USA", "UMSS", "ONG", "VIH", "UNESCO", "FMI"}
NOT_ROMAN = {"MI", "DI", "LI", "MIX"}
ROMAN = re.compile(r"^M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})$")


def sentence_case(title):
    """'DICCIONARIO DE TERMINOS' -> 'Diccionario de terminos'. Mixed-case titles are left alone."""
    letters = [c for c in title if c.isalpha()]
    if not letters or not all(c.isupper() for c in letters):
        return title
    out = []
    for w in title.split(" "):
        core = re.sub(r"^\W+|\W+$", "", w)
        is_roman = len(core) > 1 and core not in NOT_ROMAN and ROMAN.match(core)
        out.append(w if (core in KEEP_UPPER or is_roman) else w.lower())
    s = " ".join(out)
    return re.sub(r"(^\W*|[:.?!]\s+\W*)(\w)", lambda m: m.group(1) + m.group(2).upper(), s)

def search(df, field, query, fuzzy=True, cutoff=0.8):
    q = normalize(query)
    if not q:
        return df.iloc[0:0]
    words = q.split()
    key = df[f"_{field}"]

    # 1) every word must appear, in any order
    match = key.map(lambda t: all(w in t for w in words))
    if match.any() or not fuzzy:
        hits = df[match].copy()
        hits["_score"] = key[match].str.startswith(words[0]).astype(int)  # starts-with first
        return hits.sort_values("_score", ascending=False)

    # 2) nothing found -> tolerate typos
    def score(t):
        tw = t.split()
        if not tw:
            return 0
        return min(max(SequenceMatcher(None, w, x).ratio() for x in tw) for w in words)

    s = key.map(score)
    return df[s >= cutoff].assign(_score=s[s >= cutoff]).sort_values("_score", ascending=False)


### App funcionalities
# search by
field = st.radio('Buscar por:', ('Autor', 'Titulo', 'Editorial', 'Tematica'),  horizontal=True, label_visibility='collapsed')
query = st.text_input("Buscar: ", key="query", placeholder=f"{field} ")
st.button('Buscar', key='buscar')

st.markdown(" 📍 [Ir a la biblioteca](https://maps.app.goo.gl/WPFrxTAkBqteXgc4A?g_st=ic) Av. Segunda Circunvalación, Zona Frutillar")

books = load_data()
results = search(books, field.lower(), query)


# progress status
with st.spinner(text="Revisando los estantes..."):
    time.sleep(1)
    results = search(books, field.lower(), query)
    if not results.empty:
        st.success("¡Listo! Mira lo que encontramos")

# Show results
BASE = ["autor", "titulo", "tematica", "disponibilidad"]
EXTRA = {"Editorial": "editorial", "Año": "año"}   # label -> column name

extras = st.multiselect("También mostrar:", list(EXTRA), default=[], placeholder="Elegir opciones")
SHOW = BASE + [EXTRA[e] for e in extras]

if not query.strip():
    st.info("Escribe un autor o título para buscar.")
else:
    shown = len(results)
    st.caption(f"{shown} resultados" + (" (mostrando los primeros 200)" if shown == 200 else ""))
    st.table(results[SHOW].rename(columns=str.capitalize).reset_index(drop=True))


st.divider()
st.markdown('📱 [Visita nuestra página](https://achigy.github.io/biblioteca-inca/#inicio)')

# Footnotes
st.divider()
st.markdown('Recomendación de la semana')
st.iframe(
    """
    <iframe src="https://embed.tidal.com/tracks/462217141"
            width="100%" height="130"
            style="max-width:500px; color-scheme: light dark; border:0;"
            allow="encrypted-media; fullscreen; clipboard-write https://embed.tidal.com; web-share"
            sandbox="allow-same-origin allow-scripts allow-forms allow-popups allow-popups-to-escape-sandbox"
            title="TIDAL Embed Player"></iframe>
    """,
    height=130,
)
st.divider()
st.markdown("Developed by [Rober Mamani](https://robermamani.com)")
