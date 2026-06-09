import re
import unicodedata
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# =====================================================
# FUZZY MATCHING
# =====================================================

try:
    import Levenshtein

    def fuzzy_ratio(a, b):
        return Levenshtein.ratio(a, b)

except ImportError:
    try:
        from rapidfuzz.fuzz import ratio

        def fuzzy_ratio(a, b):
            return ratio(a, b) / 100

    except ImportError:
        from difflib import SequenceMatcher

        def fuzzy_ratio(a, b):
            return SequenceMatcher(None, a, b).ratio()


# =====================================================
# CONFIGURACIÓN
# =====================================================

ARCHIVO_PRODUCTOS = "wc-product-export-4-6-2026-1780596070744.csv"
ARCHIVO_BUSQUEDAS = "BARRA DE BUSQUEDAS MAYO.xlsx"
ARCHIVO_SALIDA = "resultado_matching_busquedas_desitec.xlsx"

COL_PRODUCTO = "Nombre"
COL_URL = "URL del producto"
COL_BUSQUEDA = "BUSQUEDA"
COL_REPETICIONES = "Repeticiones"
COL_CATEGORIA_PREVIA = "Unnamed: 4"
COL_EXISTENTE = "Existente"

UMBRAL_PRODUCTO_ALTO = 0.58
UMBRAL_CATEGORIA = 0.38
UMBRAL_MODELO_CERCANO = 0.92

TOP_RELACIONADOS = 8


# =====================================================
# NORMALIZACIÓN
# =====================================================


def normalizar_texto(texto):
    if pd.isna(texto):
        return ""

    texto = str(texto).lower().strip()
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")

    reemplazos = {
        "_": "-",
        "/": " ",
        "™": "",
        "®": "",
    }

    for a, b in reemplazos.items():
        texto = texto.replace(a, b)

    texto = re.sub(r"[^a-z0-9\s\-\.]", " ", texto)
    texto = re.sub(r"\s+", " ", texto).strip()

    return texto


def limpiar_modelo(modelo):
    return normalizar_texto(modelo).replace("-", "").replace(".", "").replace(" ", "")


def extraer_modelos(texto):
    """
    Extrae modelos como:
    SIGA-WTM, FSP-951, FST-951, FAPT-951, ES-200X, MS-7AF, 2W-B, 4W-B.
    También detecta modelos con letras + números.
    """
    t = normalizar_texto(texto)

    patrones = re.findall(
        r"\b[a-z]{2,8}[-][a-z0-9]{1,8}[-]?[a-z0-9]*\b|"
        r"\b[a-z]{1,8}[-]?[0-9]{1,6}[a-z0-9]*[-]?[a-z0-9]*\b|"
        r"\b[0-9]{1,4}[a-z]{1,4}[-]?[a-z0-9]{0,6}\b",
        t,
    )

    palabras_no_modelo = {
        "modulo",
        "detector",
        "sensor",
        "panel",
        "sirena",
        "camara",
        "alarma",
        "contra",
        "incendio",
        "flujo",
        "doble",
        "entrada",
        "combinado",
        "marca",
        "edwards",
        "notifier",
        "system",
        "sensor",
        "humo",
        "temperatura",
        "gas",
        "agua",
        "manual",
        "gabinete",
        "manguera",
        "valvula",
        "tuberia",
    }

    palabras_invalidas = {
        "1080p",
        "720p",
        "4k",
        "2mp",
        "4mp",
        "5mp",
        "8mp",
        "12v",
        "24v",
        "110v",
        "220v",
        "1pza",
        "2pza",
    }

    modelos_limpios = []

    for modelo in patrones:
        modelo = modelo.strip("- .")

        if not modelo:
            continue

        if modelo in palabras_no_modelo:
            continue

        if modelo in palabras_invalidas:
            continue

        if len(modelo) < 2:
            continue

        modelos_limpios.append(modelo)

    return list(dict.fromkeys(modelos_limpios))


# =====================================================
# DETECCIÓN DE MARCA, TIPO Y CATEGORÍA
# =====================================================


def tipo_dispositivo_por_texto(texto):
    t = normalizar_texto(texto)

    reglas = [
        ("Módulo", ["modulo", "módulo", "module"]),
        (
            "Detector de humo",
            [
                "detector de humo",
                "sensor de humo",
                "humo",
                "fotoelectrico",
                "fotobeam",
                "beam",
            ],
        ),
        (
            "Detector de temperatura",
            ["temperatura", "termico", "térmico", "calor", "heat"],
        ),
        (
            "Detector de gas",
            [
                "gas",
                "monogas",
                "amoníaco",
                "amoniaco",
                "monoxido",
                "oxigeno",
                "co2",
                "altair",
                "bw solo",
                "macurco",
            ],
        ),
        ("Panel", ["panel", "central"]),
        (
            "Sirena",
            [
                "sirena",
                "estrobo",
                "estroboscopica",
                "estroboscópica",
                "horn",
                "speaker",
                "bocina",
            ],
        ),
        ("Estación manual", ["estacion manual", "estación manual", "pull station"]),
        ("Cámara", ["camara", "cámara", "cctv", "dvr", "nvr", "ptz", "domo", "bullet"]),
        ("Gabinete", ["gabinete"]),
        ("Válvula", ["valvula", "válvula"]),
        ("Tubería", ["tuberia", "tubería", "cpvc", "ranurado", "cople", "brida"]),
        ("Extintor", ["extintor", "extintores"]),
        ("Espuma contra incendio", ["espuma", "afff", "foam"]),
        (
            "Tierra física y pararrayos",
            ["tierra fisica", "tierra física", "pararrayos", "varilla", "electrodo"],
        ),
        (
            "EPP",
            [
                "casco",
                "chaleco",
                "guante",
                "bota",
                "lente",
                "respirador",
                "mascarilla",
                "overol",
                "arnes",
                "careta",
            ],
        ),
        (
            "Control de acceso",
            [
                "control de acceso",
                "lector",
                "biometrico",
                "cerradura",
                "chapa",
                "tarjeta proximidad",
            ],
        ),
        (
            "Redes y cableado",
            [
                "patch cord",
                "cable utp",
                "cat6",
                "cat 6",
                "fibra optica",
                "rack",
                "jack",
                "plug",
                "panduit",
                "belden",
            ],
        ),
    ]

    for tipo, keywords in reglas:
        if any(normalizar_texto(k) in t for k in keywords):
            return tipo

    return ""


def categoria_por_busqueda(busqueda):
    """
    Reglas directas para búsquedas amplias.
    Esta función se usa como respaldo después de intentar:
    modelo, marca + tipo y TF-IDF de producto.
    """
    t = normalizar_texto(busqueda)

    reglas = [
        (
            "Detectores de gas",
            [
                "monogas",
                "gas",
                "amoníaco",
                "amoniaco",
                "monoxido",
                "oxigeno",
                "co2",
                "altair",
                "bw solo",
                "macurco",
            ],
        ),
        ("Espuma contra incendio", ["afff", "espuma", "foam"]),
        (
            "Cámaras de seguridad",
            [
                "camara",
                "cctv",
                "dvr",
                "nvr",
                "axis",
                "dahua",
                "hikvision",
                "ptz",
                "domo",
                "bullet",
            ],
        ),
        ("Estaciones manuales", ["siga-278", "estacion manual", "pull station"]),
        (
            "Módulos de alarma contra incendio",
            [
                "modulo im",
                "módulo im",
                "modulo",
                "module",
                "relevador",
                "aislador",
                "monitoreo",
            ],
        ),
        (
            "Gabinetes y mangueras contra incendio",
            ["gabinete de manguera", "manguera", "hidrante", "boquilla"],
        ),
        (
            "Válvulas y tubería contra incendio",
            [
                "victaulic",
                "vicalic",
                "tuberia",
                "valvula",
                "cpvc",
                "ranurado",
                "cople",
                "brida",
            ],
        ),
        (
            "Detectores de humo",
            [
                "detector de humo",
                "sensor de humo",
                "humo",
                "fotoelectrico",
                "fotobeam",
                "beam",
            ],
        ),
        (
            "Detectores de temperatura",
            ["termal", "termico", "temperatura", "calor", "heat"],
        ),
        ("Extintores", ["extintor", "extintores", "granada"]),
        (
            "Tierra física y pararrayos",
            [
                "tierra fisica",
                "tierra física",
                "pararrayos",
                "cable de acero",
                "conectores para cable de acero",
                "varilla",
                "electrodo",
            ],
        ),
        (
            "EPP",
            [
                "casco",
                "chaleco",
                "guante",
                "bota",
                "lente",
                "respirador",
                "mascarilla",
                "overol",
                "arnes",
                "careta",
            ],
        ),
        (
            "Alarmas contra incendio",
            ["alarma contra incendio", "sistema contra incendio"],
        ),
        (
            "Paneles de alarma contra incendio",
            ["panel de alarma", "panel contra incendio", "central contra incendio"],
        ),
        ("Gabinetes", ["gabinete", "gabinetes"]),
        (
            "Control de acceso",
            ["control de acceso", "lector", "biometrico", "cerradura", "chapa"],
        ),
        (
            "Redes y cableado",
            [
                "patch cord",
                "cable utp",
                "cat6",
                "cat 6",
                "fibra optica",
                "rack",
                "jack",
                "plug",
            ],
        ),
    ]

    for categoria, keywords in reglas:
        if any(normalizar_texto(k) in t for k in keywords):
            return categoria

    return ""


def inferir_categoria(nombre_producto):
    """
    Inferencia de categoría desde el nombre del producto.
    Se usa para construir la base de productos normalizada.
    """
    t = normalizar_texto(nombre_producto)

    reglas = [
        (
            "Cámaras de seguridad",
            [
                "camara",
                "dvr",
                "nvr",
                "ptz",
                "domo",
                "bullet",
                "hikvision",
                "dahua",
                "axis",
                "lente",
                "videograbador",
            ],
        ),
        (
            "Detectores de humo",
            [
                "detector de humo",
                "sensor de humo",
                "humo",
                "fotoelectrico",
                "fotobeam",
                "beam",
            ],
        ),
        ("Detectores de temperatura", ["temperatura", "termico", "calor", "heat"]),
        (
            "Detectores de gas",
            [
                "detector de gas",
                "detector fijo de gas",
                "gas alert",
                "detector de monoxido",
                "monoxido",
                "amoniaco",
                "hidrogeno",
                "combustible",
                "altair",
                "bw solo",
                "macurco",
            ],
        ),
        ("Extintores", ["extintor", "extintores", "co2"]),
        (
            "Paneles de alarma contra incendio",
            ["panel", "central", "fire-lite", "firelite"],
        ),
        (
            "Módulos de alarma contra incendio",
            ["modulo", "module", "relevador", "aislador", "monitoreo"],
        ),
        ("Estaciones manuales", ["estacion manual", "pull station", "manual"]),
        (
            "Sirenas y estrobos",
            ["sirena", "estrobo", "estroboscop", "horn", "speaker", "bocina"],
        ),
        ("Fuentes y baterías", ["fuente de poder", "bateria", "cargador", "ups"]),
        (
            "Gabinetes y mangueras contra incendio",
            ["gabinete de manguera", "manguera", "hidrante", "boquilla"],
        ),
        (
            "Válvulas y tubería contra incendio",
            [
                "valvula",
                "tuberia",
                "victaulic",
                "vicalic",
                "cpvc",
                "ranurado",
                "cople",
                "brida",
            ],
        ),
        ("Espuma contra incendio", ["espuma", "afff", "foam"]),
        (
            "Tierra física y pararrayos",
            [
                "tierra fisica",
                "pararrayos",
                "varilla",
                "electrodo",
                "soldadura exotermica",
                "cable de acero",
                "conector para cable",
            ],
        ),
        (
            "EPP",
            [
                "casco",
                "chaleco",
                "guante",
                "bota",
                "lente",
                "respirador",
                "mascarilla",
                "overol",
                "arnes",
                "careta",
            ],
        ),
        (
            "Control de acceso",
            [
                "control de acceso",
                "lector",
                "biometrico",
                "cerradura",
                "chapa",
                "tarjeta proximidad",
            ],
        ),
        (
            "Redes y cableado",
            [
                "patch cord",
                "cable utp",
                "cat6",
                "cat 6",
                "fibra optica",
                "rack",
                "jack",
                "plug",
                "panduit",
                "belden",
            ],
        ),
        ("Gabinetes", ["gabinete"]),
    ]

    for categoria, keywords in reglas:
        if any(normalizar_texto(k) in t for k in keywords):
            return categoria

    return "General"


def detectar_marca(nombre_producto):
    """
    Por ahora toma la primera palabra como marca.
    Ejemplo:
    Edwards Módulo Combinado... -> edwards
    Notifier Detector... -> notifier
    """
    if pd.isna(nombre_producto):
        return ""

    partes = str(nombre_producto).strip().split()

    if not partes:
        return ""

    return normalizar_texto(partes[0])


# =====================================================
# CARGA DE DATOS
# =====================================================

df_productos = pd.read_csv(ARCHIVO_PRODUCTOS, encoding="utf-8-sig")
df_busquedas = pd.read_excel(ARCHIVO_BUSQUEDAS)

# Validar columnas necesarias
columnas_productos_requeridas = [COL_PRODUCTO, COL_URL]
columnas_busquedas_requeridas = [COL_BUSQUEDA]

for col in columnas_productos_requeridas:
    if col not in df_productos.columns:
        raise ValueError(f"No existe la columna requerida en productos: {col}")

for col in columnas_busquedas_requeridas:
    if col not in df_busquedas.columns:
        raise ValueError(f"No existe la columna requerida en búsquedas: {col}")

# Mantener columnas reales necesarias
df_productos = df_productos[[COL_PRODUCTO, COL_URL]].copy()

# Limpiar productos
df_productos = df_productos.dropna(subset=[COL_PRODUCTO])
df_productos = df_productos[df_productos[COL_PRODUCTO].astype(str).str.strip() != ""]
df_productos = df_productos.drop_duplicates(subset=[COL_PRODUCTO, COL_URL])
df_productos = df_productos.reset_index(drop=True)

# Limpiar búsquedas
df_busquedas = df_busquedas[df_busquedas[COL_BUSQUEDA].notna()].copy()
df_busquedas = df_busquedas[df_busquedas[COL_BUSQUEDA].astype(str).str.strip() != ""]
df_busquedas = df_busquedas.reset_index(drop=True)


# =====================================================
# ENRIQUECIMIENTO DE PRODUCTOS
# =====================================================

df_productos["producto_normalizado"] = df_productos[COL_PRODUCTO].apply(
    normalizar_texto
)
df_productos["url_normalizada"] = (
    df_productos[COL_URL].fillna("").apply(normalizar_texto)
)

df_productos["marca_detectada"] = df_productos[COL_PRODUCTO].apply(detectar_marca)
df_productos["modelos_detectados"] = df_productos[COL_PRODUCTO].apply(extraer_modelos)
df_productos["modelos_limpios"] = df_productos["modelos_detectados"].apply(
    lambda modelos: [limpiar_modelo(m) for m in modelos]
)
df_productos["modelo_principal"] = df_productos["modelos_detectados"].apply(
    lambda modelos: modelos[0] if modelos else ""
)
df_productos["tipo_dispositivo"] = df_productos[COL_PRODUCTO].apply(
    tipo_dispositivo_por_texto
)
df_productos["categoria_inferida"] = df_productos[COL_PRODUCTO].apply(inferir_categoria)

df_productos["texto_enriquecido"] = (
    df_productos["producto_normalizado"].fillna("")
    + " "
    + df_productos["marca_detectada"].fillna("")
    + " "
    + df_productos["modelo_principal"].fillna("").apply(normalizar_texto)
    + " "
    + df_productos["tipo_dispositivo"].fillna("").apply(normalizar_texto)
    + " "
    + df_productos["categoria_inferida"].fillna("").apply(normalizar_texto)
    + " "
    + df_productos["url_normalizada"].fillna("")
).str.strip()


# =====================================================
# ENRIQUECIMIENTO DE BÚSQUEDAS
# =====================================================

df_busquedas["busqueda_normalizada"] = df_busquedas[COL_BUSQUEDA].apply(
    normalizar_texto
)


# =====================================================
# TF-IDF PRODUCTOS
# =====================================================

vectorizer_productos = TfidfVectorizer(ngram_range=(1, 3), min_df=1)

tfidf_productos = vectorizer_productos.fit_transform(df_productos["texto_enriquecido"])


# =====================================================
# TF-IDF CATEGORÍAS
# =====================================================

df_categorias = df_productos.groupby("categoria_inferida", as_index=False).agg(
    {
        COL_PRODUCTO: lambda x: list(x),
        COL_URL: lambda x: list(x),
        "texto_enriquecido": lambda x: " ".join(x),
    }
)

df_categorias["texto_categoria"] = (
    df_categorias["categoria_inferida"].apply(normalizar_texto)
    + " "
    + df_categorias["texto_enriquecido"]
)

vectorizer_categorias = TfidfVectorizer(ngram_range=(1, 3), min_df=1)

tfidf_categorias = vectorizer_categorias.fit_transform(df_categorias["texto_categoria"])


# =====================================================
# FUNCIONES DE MATCHING
# =====================================================


def buscar_producto_por_modelo(busqueda, df_productos):
    """
    Prioridad máxima:
    si la búsqueda contiene un modelo igual al modelo detectado en producto,
    se devuelve producto específico.
    """
    modelos_busqueda = extraer_modelos(busqueda)

    if not modelos_busqueda:
        return None, 0, ""

    modelos_busqueda_limpios = [limpiar_modelo(m) for m in modelos_busqueda]

    mejor_producto = None
    mejor_score = 0
    mejor_modelo = ""

    for _, producto in df_productos.iterrows():
        modelos_producto = producto.get("modelos_detectados", [])
        modelos_producto_limpios = producto.get("modelos_limpios", [])

        for modelo_producto_original, modelo_producto_limpio in zip(
            modelos_producto, modelos_producto_limpios
        ):
            if not modelo_producto_limpio:
                continue

            for modelo_busqueda_limpio in modelos_busqueda_limpios:
                if not modelo_busqueda_limpio:
                    continue

                if modelo_busqueda_limpio == modelo_producto_limpio:
                    return (
                        producto,
                        1.0,
                        f"Coincidencia directa por modelo {modelo_producto_original.upper()}",
                    )

                score = fuzzy_ratio(modelo_busqueda_limpio, modelo_producto_limpio)

                if score > mejor_score:
                    mejor_producto = producto
                    mejor_score = score
                    mejor_modelo = modelo_producto_original

    if mejor_score >= UMBRAL_MODELO_CERCANO:
        return (
            mejor_producto,
            mejor_score,
            f"Coincidencia cercana por modelo {str(mejor_modelo).upper()}. Score: {mejor_score:.2f}",
        )

    return None, mejor_score, ""


def buscar_por_marca_y_tipo(busqueda, df_productos):
    """
    Busca casos como:
    - modulo edwards
    - detector notifier
    - panel fire lite
    - sirena system sensor

    Si hay un solo producto, puede ser producto específico.
    Si hay varios, se clasifica como categoría ambigua.
    """
    t = normalizar_texto(busqueda)

    marcas_en_productos = df_productos["marca_detectada"].dropna().unique().tolist()

    marca_detectada = ""

    for marca in marcas_en_productos:
        if marca and marca in t:
            marca_detectada = marca
            break

    tipo_detectado = tipo_dispositivo_por_texto(busqueda)

    if not marca_detectada or not tipo_detectado:
        return pd.DataFrame(), "", ""

    candidatos = df_productos[
        (df_productos["marca_detectada"] == marca_detectada)
        & (df_productos["tipo_dispositivo"] == tipo_detectado)
    ]

    return candidatos, marca_detectada, tipo_detectado


def buscar_producto_tfidf(busqueda_normalizada):
    vector_busqueda = vectorizer_productos.transform([busqueda_normalizada])
    similitudes = cosine_similarity(vector_busqueda, tfidf_productos).flatten()

    indice_posicional = similitudes.argmax()
    score = float(similitudes[indice_posicional])

    idx_real = df_productos.index[indice_posicional]

    return idx_real, score


def buscar_categoria_tfidf(busqueda_normalizada):
    vector_busqueda = vectorizer_categorias.transform([busqueda_normalizada])
    similitudes = cosine_similarity(vector_busqueda, tfidf_categorias).flatten()

    indice = similitudes.argmax()
    score = float(similitudes[indice])

    return indice, score


def obtener_productos_relacionados(categoria, limite=TOP_RELACIONADOS):
    base = df_productos[df_productos["categoria_inferida"] == categoria].copy()

    if base.empty:
        return ""

    nombres = base[COL_PRODUCTO].head(limite).tolist()

    return ", ".join(nombres)


def obtener_productos_relacionados_por_similitud(
    busqueda_normalizada, categoria, limite=TOP_RELACIONADOS
):
    base = df_productos[df_productos["categoria_inferida"] == categoria].copy()

    if base.empty:
        return ""

    indices = base.index.tolist()

    vector_busqueda = vectorizer_productos.transform([busqueda_normalizada])
    similitudes = cosine_similarity(vector_busqueda, tfidf_productos).flatten()

    base["score_tmp"] = [similitudes[df_productos.index.get_loc(i)] for i in indices]

    base = base.sort_values("score_tmp", ascending=False)

    nombres = base[COL_PRODUCTO].head(limite).tolist()

    return ", ".join(nombres)


def mapear_categoria_previa(valor):
    t = normalizar_texto(valor)

    mapa = {
        "camaras de seguridad": "Cámaras de seguridad",
        "alarma": "Alarmas contra incendio",
        "contra incendio": "Alarmas contra incendio",
        "epp": "EPP",
        "tierra fisica": "Tierra física y pararrayos",
        "general": "",
    }

    return mapa.get(t, "")


# =====================================================
# CLASIFICACIÓN PRINCIPAL
# =====================================================


def clasificar_busqueda(busqueda_original, busqueda_normalizada):
    score_modelo = 0
    score_producto = 0
    score_categoria = 0

    # -------------------------------------------------
    # 1. Modelo exacto o cercano
    # -------------------------------------------------

    producto_modelo, score_modelo, detalle_modelo = buscar_producto_por_modelo(
        busqueda_original, df_productos
    )

    if producto_modelo is not None:
        return {
            "busqueda_original": busqueda_original,
            "tipo_resultado": "producto específico",
            "producto_principal": producto_modelo[COL_PRODUCTO],
            "productos_relacionados": "",
            "url_producto_principal": producto_modelo[COL_URL],
            "categoria_sugerida": producto_modelo.get("categoria_inferida", ""),
            "detalles": detalle_modelo,
            "score_modelo": score_modelo,
            "score_producto": 0,
            "score_categoria": 0,
            "nivel_confianza": "alta",
            "metodo_matching": "modelo",
        }

    # -------------------------------------------------
    # 2. Marca + tipo de dispositivo
    # -------------------------------------------------

    candidatos_marca_tipo, marca_detectada, tipo_detectado = buscar_por_marca_y_tipo(
        busqueda_original, df_productos
    )

    if len(candidatos_marca_tipo) == 1:
        producto = candidatos_marca_tipo.iloc[0]

        return {
            "busqueda_original": busqueda_original,
            "tipo_resultado": "producto específico",
            "producto_principal": producto[COL_PRODUCTO],
            "productos_relacionados": "",
            "url_producto_principal": producto[COL_URL],
            "categoria_sugerida": producto.get("categoria_inferida", ""),
            "detalles": f"Coincidencia por marca {marca_detectada.title()} y tipo {tipo_detectado}",
            "score_modelo": 0,
            "score_producto": 0.80,
            "score_categoria": 0,
            "nivel_confianza": "media",
            "metodo_matching": "marca + tipo",
        }

    if len(candidatos_marca_tipo) > 1:
        relacionados = ", ".join(
            candidatos_marca_tipo[COL_PRODUCTO].head(TOP_RELACIONADOS).tolist()
        )

        return {
            "busqueda_original": busqueda_original,
            "tipo_resultado": "categoría ambigua",
            "producto_principal": "",
            "productos_relacionados": relacionados,
            "url_producto_principal": "",
            "categoria_sugerida": f"{tipo_detectado}s {marca_detectada.title()}",
            "detalles": f"Coincidencia por marca y tipo, pero existen {len(candidatos_marca_tipo)} productos posibles",
            "score_modelo": 0,
            "score_producto": 0.60,
            "score_categoria": 0,
            "nivel_confianza": "media",
            "metodo_matching": "marca + tipo ambiguo",
        }

    # -------------------------------------------------
    # 3. TF-IDF contra productos
    # -------------------------------------------------

    idx_producto_tfidf, score_producto = buscar_producto_tfidf(busqueda_normalizada)
    producto_tfidf = df_productos.loc[idx_producto_tfidf]

    if score_producto >= UMBRAL_PRODUCTO_ALTO:
        return {
            "busqueda_original": busqueda_original,
            "tipo_resultado": "producto específico",
            "producto_principal": producto_tfidf[COL_PRODUCTO],
            "productos_relacionados": "",
            "url_producto_principal": producto_tfidf[COL_URL],
            "categoria_sugerida": producto_tfidf.get("categoria_inferida", ""),
            "detalles": f"Coincidencia alta por texto TF-IDF. Score: {score_producto:.2f}",
            "score_modelo": 0,
            "score_producto": score_producto,
            "score_categoria": 0,
            "nivel_confianza": "media",
            "metodo_matching": "tf-idf producto",
        }

    # -------------------------------------------------
    # 4. Categoría por reglas
    # -------------------------------------------------

    categoria_directa = categoria_por_busqueda(busqueda_original)

    if categoria_directa:
        relacionados = obtener_productos_relacionados_por_similitud(
            busqueda_normalizada, categoria_directa, TOP_RELACIONADOS
        )

        return {
            "busqueda_original": busqueda_original,
            "tipo_resultado": "categoría",
            "producto_principal": "",
            "productos_relacionados": relacionados,
            "url_producto_principal": "",
            "categoria_sugerida": categoria_directa,
            "detalles": "Clasificación por búsqueda amplia o familia de producto",
            "score_modelo": 0,
            "score_producto": score_producto,
            "score_categoria": 0,
            "nivel_confianza": "media",
            "metodo_matching": "regla categoría",
        }

    # -------------------------------------------------
    # 5. Categoría TF-IDF
    # -------------------------------------------------

    idx_categoria_tfidf, score_categoria = buscar_categoria_tfidf(busqueda_normalizada)

    if score_categoria >= UMBRAL_CATEGORIA:
        categoria = df_categorias.iloc[idx_categoria_tfidf]["categoria_inferida"]

        relacionados = obtener_productos_relacionados_por_similitud(
            busqueda_normalizada, categoria, TOP_RELACIONADOS
        )

        return {
            "busqueda_original": busqueda_original,
            "tipo_resultado": "categoría",
            "producto_principal": "",
            "productos_relacionados": relacionados,
            "url_producto_principal": "",
            "categoria_sugerida": categoria,
            "detalles": f"Coincidencia por categoría TF-IDF. Score: {score_categoria:.2f}",
            "score_modelo": 0,
            "score_producto": score_producto,
            "score_categoria": score_categoria,
            "nivel_confianza": "baja",
            "metodo_matching": "tf-idf categoría",
        }

    # -------------------------------------------------
    # 6. Sin coincidencia
    # -------------------------------------------------

    return {
        "busqueda_original": busqueda_original,
        "tipo_resultado": "sin coincidencia",
        "producto_principal": "",
        "productos_relacionados": "",
        "url_producto_principal": "",
        "categoria_sugerida": "",
        "detalles": "No se encontró coincidencia suficiente",
        "score_modelo": score_modelo,
        "score_producto": score_producto,
        "score_categoria": score_categoria,
        "nivel_confianza": "nula",
        "metodo_matching": "sin coincidencia",
    }


def expandir_productos_relacionados(df_resultado):
    """
    Convierte los productos relacionados de una sola celda
    a varias filas independientes.

    Aplica principalmente para:
    - categoría
    - categoría ambigua
    """

    filas_expandidas = []

    for _, row in df_resultado.iterrows():
        tipo_resultado = row.get("tipo_resultado", "")
        productos_relacionados = row.get("productos_relacionados", "")

        if (
            tipo_resultado in ["categoría", "categoría ambigua"]
            and isinstance(productos_relacionados, str)
            and productos_relacionados.strip() != ""
        ):
            lista_productos = [
                p.strip() for p in productos_relacionados.split(",") if p.strip()
            ]

            for producto_relacionado in lista_productos:
                nueva_fila = row.copy()

                nueva_fila["producto_relacionado"] = producto_relacionado
                nueva_fila["productos_relacionados"] = producto_relacionado

                # Intentar traer URL del producto relacionado
                match_producto = df_productos[
                    df_productos[COL_PRODUCTO] == producto_relacionado
                ]

                if not match_producto.empty:
                    nueva_fila["url_producto_relacionado"] = match_producto.iloc[0][
                        COL_URL
                    ]
                else:
                    nueva_fila["url_producto_relacionado"] = ""

                filas_expandidas.append(nueva_fila)

        else:
            nueva_fila = row.copy()
            nueva_fila["producto_relacionado"] = ""
            nueva_fila["url_producto_relacionado"] = ""
            filas_expandidas.append(nueva_fila)

    return pd.DataFrame(filas_expandidas)


# =====================================================
# EJECUCIÓN
# =====================================================

resultados = []

for _, row in df_busquedas.iterrows():
    busqueda_original = row[COL_BUSQUEDA]
    busqueda_normalizada = row["busqueda_normalizada"]

    resultado = clasificar_busqueda(busqueda_original, busqueda_normalizada)

    resultado["repeticiones"] = row.get(COL_REPETICIONES, "")
    resultado["categoria_previa"] = row.get(COL_CATEGORIA_PREVIA, "")
    resultado["existente_previo"] = row.get(COL_EXISTENTE, "")

    resultados.append(resultado)

# =====================================================
# ORDEN FINAL DE COLUMNAS
# =====================================================

df_resultado = pd.DataFrame(resultados)

df_resultado_expandido = expandir_productos_relacionados(df_resultado)

columnas_finales = [
    "busqueda_original",
    "tipo_resultado",
    "producto_principal",
    "productos_relacionados",
    "producto_relacionado",
    "url_producto_principal",
    "url_producto_relacionado",
    "categoria_sugerida",
    "detalles",
    "score_modelo",
    "score_producto",
    "score_categoria",
    "nivel_confianza",
    "metodo_matching",
    "repeticiones",
    "categoria_previa",
    "existente_previo",
]

df_resultado_expandido = df_resultado_expandido[columnas_finales]


# =====================================================
# RESUMEN
# =====================================================

resumen = (
    df_resultado.groupby(["tipo_resultado", "nivel_confianza"], dropna=False)
    .size()
    .reset_index(name="total")
    .sort_values("total", ascending=False)
)

# =====================================================
# EXPORTAR EXCEL
# =====================================================

with pd.ExcelWriter(ARCHIVO_SALIDA, engine="openpyxl") as writer:
    df_resultado_expandido.to_excel(writer, index=False, sheet_name="Matching")
    df_resultado.to_excel(writer, index=False, sheet_name="Matching_original")
    resumen.to_excel(writer, index=False, sheet_name="Resumen")

    df_productos[
        [
            COL_PRODUCTO,
            COL_URL,
            "marca_detectada",
            "tipo_dispositivo",
            "categoria_inferida",
            "modelos_detectados",
            "modelo_principal",
            "texto_enriquecido",
        ]
    ].to_excel(writer, index=False, sheet_name="Productos_normalizados")

    df_productos[
        [
            "categoria_inferida",
            COL_PRODUCTO,
            COL_URL,
        ]
    ].sort_values(
        ["categoria_inferida", COL_PRODUCTO]
    ).to_excel(writer, index=False, sheet_name="Categorias")

print(f"Archivo generado: {ARCHIVO_SALIDA}")
