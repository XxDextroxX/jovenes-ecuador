# Extractor de Palabras Clave con NLP

## Descripción

Este proyecto implementa un sistema de análisis de texto en español para extraer palabras clave y temas relevantes de documentos utilizando técnicas de Procesamiento de Lenguaje Natural (NLP) y aprendizaje automático.

## Características Principales

### 1. Preprocesamiento Avanzado de Texto
- **Tokenización y lematización** usando SpaCy para español
- **Filtrado inteligente** que excluye:
  - Números y caracteres no alfabéticos
  - Stop words (palabras comunes sin valor semántico)
  - Palabras cortas (menos de 4 letras)
  - Entidades de lugares (LOC) y personas (PER)
  - Stop words personalizadas configurables

### 2. Extracción de Palabras Clave con TF-IDF
- **TF-IDF (Term Frequency-Inverse Document Frequency)**: Identifica palabras importantes en el corpus
- **N-gramas**: Soporta unigramas y bigramas (palabras individuales y pares de palabras)
- **Análisis por documento**: Extrae las top palabras clave de cada archivo
- **Análisis global**: Identifica las palabras más relevantes del conjunto completo

### 3. Modelado de Temas con LDA
- **LDA (Latent Dirichlet Allocation)**: Descubre temas latentes en los documentos
- Identifica automáticamente grupos temáticos
- Configurable para diferentes números de temas

### 4. Visualizaciones
- **Word Cloud**: Nube de palabras con las keywords más frecuentes
- **Gráfico de Barras**: Ranking visual de las top 20 palabras clave globales con sus puntajes TF-IDF

## Dependencias

```bash
pip install spacy gensim wordcloud matplotlib scikit-learn
python -m spacy download es_core_news_sm
```

### Librerías Utilizadas
- **spaCy**: Procesamiento de lenguaje natural
- **Gensim**: Modelado de temas (LDA)
- **scikit-learn**: TF-IDF vectorization
- **WordCloud**: Generación de nubes de palabras
- **Matplotlib**: Visualizaciones

## Estructura del Código

### Funciones Principales

1. **`preprocess_text(text)`**
   - Limpia y prepara el texto para análisis
   - Retorna lista de tokens lematizados

2. **`calculate_tfidf(texts)`**
   - Calcula la matriz TF-IDF
   - Soporta n-gramas (1-2 palabras)
   - Retorna matriz y nombres de características

3. **`calculate_lda(preprocessed_texts, num_topics=4)`**
   - Entrena modelo LDA para descubrir temas
   - Retorna modelo y diccionario

4. **`extract_keywords(tfidf_matrix, feature_names, document_names, top_n=10)`**
   - Extrae las top N keywords por documento
   - Calcula keywords globales
   - Imprime resultados y retorna datos

5. **`generate_wordcloud(preprocessed_texts)`**
   - Genera visualización de nube de palabras

6. **`generate_bar_plot(top_words, top_scores)`**
   - Crea gráfico de barras con las palabras clave

7. **`main()`**
   - Función principal que orquesta todo el flujo

## Uso

### Estructura de Archivos Esperada
```
/content/data/
  ├── documento1.txt
  ├── documento2.txt
  └── documento3.txt
```

### Ejecución
```python
# Ejecutar la función principal
main()
```

### Salida
El programa genera:
- Lista de top keywords por cada documento
- Lista de top 20 keywords globales
- Temas identificados por LDA (4 temas por defecto)
- Word Cloud visual
- Gráfico de barras de palabras clave

## Configuración Personalizable

### Ajustar Stop Words
```python
custom_stopwords = {'ecuador', 'años', 'día', 'ser', 'van', 'si', '65'}
```

### Cambiar Número de Temas LDA
```python
calculate_lda(preprocessed_texts, num_topics=5)  # Cambiar de 4 a 5 temas
```

### Modificar Top N Keywords
```python
extract_keywords(tfidf_matrix, feature_names, document_names, top_n=15)
```

### Ajustar Parámetros TF-IDF
```python
TfidfVectorizer(
    max_features=500,    # Número máximo de características
    ngram_range=(1, 2),  # Unigramas y bigramas
    min_df=2,            # Frecuencia mínima en documentos
    max_df=0.8           # Frecuencia máxima (80% de docs)
)
```

## Casos de Uso

- Análisis de documentos legales
- Extracción de temas en artículos periodísticos
- Análisis de contenido en redes sociales
- Investigación académica sobre corpus de textos
- SEO y análisis de contenido web

## Notas Técnicas

- **Idioma**: Optimizado para español (modelo `es_core_news_sm`)
- **Formato de entrada**: Archivos `.txt` codificados en UTF-8
- **Rendimiento**: Escalable para múltiples documentos
- **Visualizaciones**: Generadas con Matplotlib y WordCloud

## Próximas Mejoras Potenciales

- Soporte para múltiples idiomas
- Exportación de resultados a CSV/JSON
- Interfaz web para carga de documentos
- Análisis de sentimientos
- Clustering de documentos similares
- Integración con bases de datos

---

**Desarrollado con**: Python 3.x | SpaCy | Gensim | scikit-learn
