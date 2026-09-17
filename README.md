# Scraping Keywords Relacion

> Motor de clasificación de consultas de búsqueda y matching contra catálogo de productos utilizando TF-IDF, fuzzy matching y reglas de negocio en Python.

[![GitHub issues](https://img.shields.io/github/issues/saul-greyna/Scraping-Keywords-Relacion?style=flat-square)](https://github.com/saul-greyna/Scraping-Keywords-Relacion/issues)
[![GitHub stars](https://img.shields.io/github/stars/saul-greyna/Scraping-Keywords-Relacion?style=flat-square)](https://github.com/saul-greyna/Scraping-Keywords-Relacion/stargazers)
[![GitHub license](https://img.shields.io/github/license/saul-greyna/Scraping-Keywords-Relacion?style=flat-square)](https://github.com/saul-greyna/Scraping-Keywords-Relacion/blob/main/LICENSE)
[![Python](https://img.shields.io/badge/Python-3.x-3776ab?logo=python)](https://www.python.org/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-TF--IDF-f7931e?logo=scikit-learn)](https://scikit-learn.org/)

---

## Tabla de contenidos

- [Acerca del proyecto](#acerca-del-proyecto)
- [Características](#características)
- [Tecnologías](#tecnologías)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Pipeline de matching](#pipeline-de-matching)
- [Requisitos previos](#requisitos-previos)
- [Instalación](#instalación)
- [Uso](#uso)
- [Hojas del reporte](#hojas-del-reporte)
- [Umbrales de clasificación](#umbrales-de-clasificación)
- [Contribución](#contribución)
- [Licencia](#licencia)

---

## Acerca del proyecto

**Scraping Keywords Relacion** es un motor de clasificación que analiza las consultas de la barra de búsqueda de e-commerce (Desitec, Equipos de Seguridad México, Sistema Contra Incendio) y las compara contra un catálogo de productos de WooCommerce. Determina qué consulta coincide con un producto específico, una categoría, o no tiene coincidencia.

> **Nota:** A diferencia de los otros proyectos de scraping, este NO rastrea la web. Es un análisis offline que utiliza técnicas de NLP y machine learning.

---

## Características

- **Carga de datos** — CSV de WooCommerce + XLSX de búsquedas reales
- **Normalización de texto** — Eliminación de acentos, símbolos especiales (`™`, `®`), reemplazos inteligentes
- **Enriquecimiento de productos** — Detección automática de marca, extracción de modelos con regex, clasificación de tipo de dispositivo
- **Pipeline de matching de 6 niveles** — De coincidencia exacta a TF-IDF por categorías
- **Expansión por categoría** — Las búsquedas de categoría se expanden en filas individuales por cada producto relacionado
- **Exportación multi-hoja** — 5 hojas en el reporte Excel de salida

---

## Tecnologías

| Tecnología | Propósito |
|------------|-----------|
| Python | Runtime |
| pandas | Carga, limpieza y manipulación de datos |
| scikit-learn | Vectorización TF-IDF y similitud coseno |
| rapidfuzz | Fuzzy matching de modelos (fallback: Levenshtein → difflib) |
| openpyxl | Escritura de archivos XLSX multi-hoja |
| re / unicodedata | Normalización de texto y extracción de modelos |

---

## Estructura del proyecto

```
Scraping Keywords Relacion/
├── README.md
├── app.py                          # Script principal (~1200 líneas)
├── BARRA DE BUSQUEDAS MAYO.xlsx    # Input: búsquedas reales (gitignored)
├── wc-product-export-*.csv         # Input: catálogo WooCommerce (gitignored)
├── resultado_matching_busquedas_desitec.xlsx  # Output generado (gitignored)
└── venv/                           # Entorno virtual Python (gitignored)
```

---

## Pipeline de matching

El sistema aplica los métodos en orden de prioridad:

| Prioridad | Método | Confianza | Descripción |
|-----------|--------|-----------|-------------|
| 1 | Modelo exacto | Alta | Coincidencia exacta de modelo (ej: `FSP-951`) |
| 2 | Modelo cercano | Alta | Fuzzy ratio ≥ 0.92 (ej: `FSP951` ≈ `FSP-951`) |
| 3 | Marca + tipo (único) | Media | Marca y tipo de dispositivo, un solo producto |
| 4 | Marca + tipo (múltiple) | Media | Marca y tipo, varios candidatos → "categoría ambigua" |
| 5 | TF-IDF producto | Media | Similitud coseno ≥ 0.58 contra productos |
| 6 | Reglas directas | Media | Categoría por palabras clave |
| 7 | TF-IDF categoría | Baja | Similitud coseno ≥ 0.38 contra categorías |
| — | Sin coincidencia | Nula | Ningún método alcanza el umbral |

### Flujo

```
CSV Productos WooCommerce
    │
    ▼ read_csv
Enriquecimiento (Marca · Modelo · Tipo · Categoría)
    │
    ├──► TF-IDF Productos
    └──► TF-IDF Categorías

XLSX Búsquedas Mayo
    │
    ▼ read_excel + Normalización
Pipeline de Matching (6 niveles)
    │
    ▼
Expansión por productos relacionados
    │
    ▼
resultado_matching_busquedas_desitec.xlsx
```

---

## Requisitos previos

- Python 3.x
- pip

---

## Instalación

```bash
# Clonar el repositorio
git clone https://github.com/saul-greyna/Scraping-Keywords-Relacion.git
cd "Scraping Keywords Relacion"

# Crear entorno virtual
python -m venv venv

# Activar entorno virtual
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Instalar dependencias
pip install pandas scikit-learn openpyxl rapidfuzz
```

---

## Uso

```bash
# Asegúrate de estar en el entorno virtual
python app.py
```

**Salida esperada:**
```
Archivo generado: resultado_matching_busquedas_desitec.xlsx
```

---

## Hojas del reporte

### `Matching`
Resultado expandido — una fila por cada combinación búsqueda + producto relacionado.

| Columna | Descripción |
|---------|-------------|
| `busqueda_original` | Texto tal como lo escribió el usuario |
| `tipo_resultado` | `producto específico` / `categoría` / `sin coincidencia` |
| `producto_principal` | Nombre del producto exacto (si aplica) |
| `productos_relacionados` | Producto individual expandido |
| `url_producto_principal` | URL del producto en WooCommerce |
| `categoria_sugerida` | Categoría asignada |
| `score_modelo` | Score fuzzy de modelo (0–1) |
| `score_producto` | Score TF-IDF contra productos (0–1) |
| `score_categoria` | Score TF-IDF contra categorías (0–1) |
| `nivel_confianza` | `alta` / `media` / `baja` / `nula` |
| `metodo_matching` | Método utilizado |
| `repeticiones` | Cantidad de veces buscada |

### `Matching_original`
Resultado sin expandir — una fila por búsqueda con todos los productos relacionados en una celda.

### `Resumen`
Agrupación por `tipo_resultado` y `nivel_confianza` con totales.

### `Productos_normalizados`
Catálogo completo con columnas derivadas: marca, tipo, categoría, modelos detectados y texto enriquecido.

### `Categorias`
Vista ordenada de productos por categoría inferida.

---

## Umbrales de clasificación

```python
UMBRAL_PRODUCTO_ALTO  = 0.58   # TF-IDF mínimo para producto específico
UMBRAL_CATEGORIA      = 0.38   # TF-IDF mínimo para categoría
UMBRAL_MODELO_CERCANO = 0.92   # Fuzzy ratio mínimo para modelo cercano
TOP_RELACIONADOS      = 8      # Máximo de productos relacionados por categoría
```

---

## Contribución

Las contribuciones son bienvenidas. Para cambios grandes, por favor abre un issue primero.

1. Haz fork del repositorio
2. Crea una rama para tu feature (`git checkout -b feature/nueva-funcionalidad`)
3. Haz commit de tus cambios (`git commit -m 'Agregar nueva funcionalidad'`)
4. Push a la rama (`git push origin feature/nueva-funcionalidad`)
5. Abre un Pull Request

---

## Licencia

Distribuido bajo la licencia MIT. Consulta `LICENSE` para más información.

---

**Desarrollado por [Saul Greyna](https://github.com/saul-greyna)**
