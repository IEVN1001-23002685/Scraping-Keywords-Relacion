# Scraping Keywords Relacion - Estado del Proyecto v1.0

## 📊 Resumen

El proyecto **Scraping Keywords Relacion** es **completamente funcional** y tiene como objetivo clasificar las consultas de la barra de busqueda de Desitec, Equipos de Seguridad México y Sistema Contra Incendio contra el catálogo de productos. Para asi detenrminar que consulta desde un rango muy especifico o ambiguo coincide con un producto de la tienda. Genera un reporte de matching que relaciona cada búsqueda con:
- Un **producto específico** del catálogo (si hay coincidencia exacta o cercana)
- Una **categoría de producto** (si la búsqueda es amplia)
- O la marca como **sin coincidencia** (cuando ningún método alcanza el umbral)

---

## ✅ Funcionalidades Implementadas

### 1️⃣ **Carga y Limpieza de Datos**
- ✅ Carga catálogo de productos desde CSV exportado de WooCommerce
- ✅ Carga el Informe de barra de busqueda desde XLSX (mayo)
- ✅ Deduplicación y limpieza de registros vacíos en ambas fuentes

### 2️⃣ **Normalización de Texto**
- ✅ Eliminación de acentos, símbolos especiales (`™`, `®`)
- ✅ Reemplazos inteligentes (`_` → `-`, `/` → espacio)
- ✅ Normalización de modelos de producto:
  ```
  "FMM-101"          → "fmm101"
  "módulo FMM-101"   → "modulo fmm 101"
  "FMM_101/notifier" → "fmm 101 notifier"
  ```

### 3️⃣ **Enriquecimiento de Productos**
- ✅ Detección automática de marca (primera palabra del nombre)
- ✅ Extracción de modelos con regex (patrones tipo `FSP-951`, `SIGA-WTM`, `2W-B`)
- ✅ Clasificación de tipo de dispositivo (detector de humo, panel, módulo, sirena, etc.)
- ✅ Inferencia de categoría por reglas de palabras clave
- ✅ Construcción de texto enriquecido para vectorización TF-IDF

### 4️⃣ **Pipeline de Matching (6 niveles)**
El sistema aplica los métodos en orden de prioridad:

| Prioridad | Método | Confianza |
|-----------|--------|-----------|
| 1 | Coincidencia exacta por modelo | Alta |
| 2 | Coincidencia cercana por modelo (fuzzy ≥ 0.92) | Alta |
| 3 | Marca + tipo de dispositivo (único producto) | Media |
| 4 | Marca + tipo de dispositivo (varios candidatos) | Media |
| 5 | TF-IDF contra productos (score ≥ 0.58) | Media |
| 6 | Categoría por reglas directas | Media |
| 7 | TF-IDF contra categorías (score ≥ 0.38) | Baja |
| — | Sin coincidencia | Nula |

### 5️⃣ **Expansión de Resultados por Categoría**
- ✅ Búsquedas clasificadas como "categoría" o "categoría ambigua" se expanden en filas individuales por cada producto relacionado
- ✅ Resolución de URL por producto relacionado

### 6️⃣ **Exportación XLSX Multi-hoja**
- ✅ Reporte completo en 5 hojas

---

## 📁 Estructura del Proyecto

```
Scraping Keywords Relacion/
├── app.py                                              ← Script principal
├── BARRA DE BUSQUEDAS MAYO.xlsx                        ← Input: búsquedas reales
├── wc-product-export-4-6-2026-1780596070744.csv        ← Input: catálogo WooCommerce
├── resultado_matching_busquedas_desitec.xlsx           ← Output generado
└── venv/                                               ← Entorno virtual Python
```

---

## 🔄 Flujo de Ejecución

```mermaid
graph LR
    A["CSV Productos\nWooCommerce"] -->|read_csv| B["Enriquecimiento\nMarca · Modelo · Tipo · Categoría"]
    C["XLSX Búsquedas\nMayo"] -->|read_excel| D["Normalización\nbúsquedas"]

    B --> E["TF-IDF\nProductos"]
    B --> F["TF-IDF\nCategorías"]

    D --> G["Pipeline\nde Matching\n6 niveles"]
    E --> G
    F --> G

    G --> H["Expansión por\nproductos relacionados"]
    H --> I["resultado_matching_busquedas_desitec.xlsx"]
```

---

## 📋 Archivos Generados

| Archivo | Descripción |
|---------|-------------|
| `resultado_matching_busquedas_desitec.xlsx` | Reporte completo de matching |

---

## 📊 Hojas del Reporte de Salida

### `Matching`
Resultado expandido — una fila por cada combinación búsqueda + producto relacionado.

| Columna | Descripción |
|---------|-------------|
| `busqueda_original` | Texto tal como lo escribió el usuario |
| `tipo_resultado` | `producto específico` / `categoría` / `categoría ambigua` / `sin coincidencia` |
| `producto_principal` | Nombre del producto exacto (si aplica) |
| `productos_relacionados` | Producto individual expandido (si es categoría) |
| `producto_relacionado` | Mismo valor que `productos_relacionados` |
| `url_producto_principal` | URL del producto en WooCommerce |
| `url_producto_relacionado` | URL del producto relacionado |
| `categoria_sugerida` | Categoría asignada |
| `detalles` | Descripción del método y score aplicado |
| `score_modelo` | Score fuzzy de modelo (0–1) |
| `score_producto` | Score TF-IDF contra productos (0–1) |
| `score_categoria` | Score TF-IDF contra categorías (0–1) |
| `nivel_confianza` | `alta` / `media` / `baja` / `nula` |
| `metodo_matching` | Método usado (`modelo`, `marca + tipo`, `tf-idf producto`, etc.) |
| `repeticiones` | Cantidad de veces buscada (del reporte original) |
| `categoria_previa` | Categoría manual del reporte de búsquedas |
| `existente_previo` | Columna de existencia del reporte original |

### `Matching_original`
Resultado sin expandir — una fila por búsqueda, con todos los productos relacionados en una sola celda.

### `Resumen`
Agrupación por `tipo_resultado` y `nivel_confianza` con totales.

### `Productos_normalizados`
Catálogo completo con columnas derivadas: marca, tipo, categoría, modelos detectados y texto enriquecido para TF-IDF.

### `Categorias`
Vista ordenada de productos por categoría inferida.

---

## 🎯 Umbrales de Clasificación

```python
UMBRAL_PRODUCTO_ALTO    = 0.58   # TF-IDF mínimo para considerar producto específico
UMBRAL_CATEGORIA        = 0.38   # TF-IDF mínimo para asignar categoría
UMBRAL_MODELO_CERCANO   = 0.92   # Fuzzy ratio mínimo para modelo cercano
TOP_RELACIONADOS        = 8      # Máximo de productos relacionados por categoría
```

---

## 🚀 Cómo Ejecutar

```bash
cd "C:\Users\Saul\Documents\Proyectos\Scraping Keywords Relacion"

# Activar entorno virtual
venv\Scripts\activate

# Instalar dependencias (primera vez)
pip install pandas scikit-learn openpyxl rapidfuzz

# Ejecutar
python app.py
```

**Salida esperada:**
```
Archivo generado: resultado_matching_busquedas_desitec.xlsx
```

---

## 🔧 Tecnologías Utilizadas

- **Python** — Runtime
- **pandas** — Carga, limpieza y exportación de datos
- **scikit-learn** — Vectorización TF-IDF y similitud coseno
- **rapidfuzz / Distancia de Levenshtein / difflib** — Fuzzy matching de modelos (fallback automático)
- **openpyxl** — Escritura de XLSX multi-hoja
- **re / unicodedata** — Normalización y extracción de modelos

---

## 📝 Historial de Versiones

| Versión | Cambio Principal |
|---------|------------------|
| v1.0.0 | Pipeline completo de matching con 6 niveles, TF-IDF y fuzzy matching |

---

**Estado:** ✅ **PRODUCCIÓN - COMPLETAMENTE FUNCIONAL**
