"""
Módulo de extracción de keywords desde artículos
Basado en TF-IDF y procesamiento NLP
"""
import re
from collections import Counter
from sklearn.feature_extraction.text import TfidfVectorizer
from typing import List, Tuple, Dict
import pandas as pd

# Stopwords en español
SPANISH_STOPWORDS = set([
    'el', 'la', 'de', 'que', 'y', 'a', 'en', 'un', 'ser', 'se', 'no', 'haber',
    'por', 'con', 'su', 'para', 'como', 'estar', 'tener', 'le', 'lo', 'todo',
    'pero', 'más', 'hacer', 'o', 'poder', 'decir', 'este', 'ir', 'otro', 'ese',
    'la', 'si', 'me', 'ya', 'ver', 'porque', 'dar', 'cuando', 'él', 'muy',
    'sin', 'vez', 'mucho', 'saber', 'qué', 'sobre', 'mi', 'alguno', 'mismo',
    'yo', 'también', 'hasta', 'año', 'dos', 'querer', 'entre', 'así', 'primero',
    'desde', 'grande', 'eso', 'ni', 'nos', 'llegar', 'pasar', 'tiempo', 'ella',
    'sí', 'día', 'uno', 'bien', 'poco', 'deber', 'entonces', 'poner', 'cosa',
    'tanto', 'hombre', 'parecer', 'nuestro', 'tan', 'donde', 'ahora', 'parte',
    'después', 'vida', 'quedar', 'siempre', 'creer', 'hablar', 'llevar', 'dejar',
    'nada', 'cada', 'seguir', 'menos', 'nuevo', 'encontrar', 'algo', 'solo',
    'decir', 'esto', 'estos', 'esa', 'esas', 'aquí', 'allí', 'allá', 'ser',
    'van', 'años', 'fue', 'sido', 'ha', 'han', 'hay', 'había', 'hubo',
    'ecuador', 'ecuatoriano', 'ecuatoriana', 'ecuatorianos', 'ecuatorianas',
    'país', 'nacional', 'quito', 'guayaquil', 'cuenca'
])

# Palabras adicionales para excluir (nombres propios comunes, lugares, etc)
ADDITIONAL_STOPWORDS = {
    'dijo', 'indicó', 'señaló', 'afirmó', 'explicó', 'manifestó', 'sostuvo',
    'comentó', 'expresó', 'destacó', 'precisó', 'agregó', 'mencionó',
    'según', 'través', 'además', 'mientras', 'respecto', 'frente', 'ante'
}

ALL_STOPWORDS = SPANISH_STOPWORDS.union(ADDITIONAL_STOPWORDS)


class KeywordExtractor:
    """
    Extractor de keywords usando TF-IDF y procesamiento de texto
    """

    def __init__(self, min_word_length: int = 4, ngram_range: Tuple[int, int] = (1, 2)):
        """
        Inicializa el extractor de keywords

        Args:
            min_word_length: Longitud mínima de palabras a considerar
            ngram_range: Rango de n-gramas (1,1) = unigrams, (1,2) = unigrams+bigrams
        """
        self.min_word_length = min_word_length
        self.ngram_range = ngram_range
        self.vectorizer = None

    def preprocess_text(self, text: str) -> str:
        """
        Preprocesa un texto: limpieza básica

        Args:
            text: Texto a preprocesar

        Returns:
            Texto limpio
        """
        if not text:
            return ""

        # Convertir a minúsculas
        text = text.lower()

        # Eliminar URLs
        text = re.sub(r'http\S+|www\S+', '', text)

        # Eliminar emails
        text = re.sub(r'\S+@\S+', '', text)

        # Eliminar números standalone
        text = re.sub(r'\b\d+\b', '', text)

        # Eliminar caracteres especiales excepto espacios y guiones
        text = re.sub(r'[^a-záéíóúñü\s\-]', ' ', text)

        # Eliminar múltiples espacios
        text = re.sub(r'\s+', ' ', text)

        return text.strip()

    def extract_from_texts(
        self,
        texts: List[str],
        titles: List[str] = None,
        top_n: int = 50,
        min_df: int = 2,
        max_df: float = 0.8
    ) -> List[Dict[str, any]]:
        """
        Extrae keywords desde múltiples textos usando TF-IDF

        Args:
            texts: Lista de textos (contenidos de artículos)
            titles: Lista de títulos (opcional, se les da más peso)
            top_n: Número de keywords a retornar
            min_df: Mínima frecuencia de documento (palabras que aparecen en al menos N docs)
            max_df: Máxima frecuencia de documento (excluir palabras muy comunes)

        Returns:
            Lista de dicts con {'keyword': str, 'score': float, 'count': int}
        """
        if not texts:
            return []

        # Preprocesar textos
        processed_texts = [self.preprocess_text(text) for text in texts]

        # Si hay títulos, darles más peso (repetir 3 veces)
        if titles:
            processed_titles = [self.preprocess_text(title) for title in titles]
            combined_texts = [
                f"{title} {title} {title} {text}"
                for title, text in zip(processed_titles, processed_texts)
            ]
        else:
            combined_texts = processed_texts

        # Crear vectorizer con parámetros optimizados
        self.vectorizer = TfidfVectorizer(
            max_features=500,
            ngram_range=self.ngram_range,
            min_df=min_df,
            max_df=max_df,
            stop_words=list(ALL_STOPWORDS),
            token_pattern=r'\b[a-záéíóúñü]{' + str(self.min_word_length) + r',}\b'
        )

        try:
            # Calcular TF-IDF
            tfidf_matrix = self.vectorizer.fit_transform(combined_texts)
            feature_names = self.vectorizer.get_feature_names_out()

            # Sumar scores globales
            global_scores = tfidf_matrix.sum(axis=0).A1

            # Contar en cuántos documentos aparece cada término
            doc_counts = (tfidf_matrix > 0).sum(axis=0).A1

            # Crear lista de resultados
            keywords = []
            for idx, (score, count) in enumerate(zip(global_scores, doc_counts)):
                if score > 0:
                    keywords.append({
                        'keyword': feature_names[idx],
                        'score': float(score),
                        'count': int(count)
                    })

            # Ordenar por score descendente
            keywords.sort(key=lambda x: x['score'], reverse=True)

            # Retornar top N
            return keywords[:top_n]

        except Exception as e:
            print(f"Error en extracción de keywords: {e}")
            return []

    def extract_from_single_text(
        self,
        text: str,
        title: str = "",
        top_n: int = 10
    ) -> List[str]:
        """
        Extrae keywords de un solo texto usando frecuencia simple

        Args:
            text: Texto a analizar
            title: Título (opcional)
            top_n: Número de keywords a retornar

        Returns:
            Lista de keywords
        """
        # Preprocesar
        processed_text = self.preprocess_text(text)

        if title:
            processed_title = self.preprocess_text(title)
            # Dar más peso al título
            processed_text = f"{processed_title} {processed_title} {processed_title} {processed_text}"

        # Tokenizar
        words = processed_text.split()

        # Filtrar palabras
        filtered_words = [
            word for word in words
            if len(word) >= self.min_word_length
            and word not in ALL_STOPWORDS
            and not word.isdigit()
        ]

        # Contar frecuencias
        word_counts = Counter(filtered_words)

        # Extraer bigramas también
        bigrams = []
        for i in range(len(words) - 1):
            if (len(words[i]) >= self.min_word_length and
                len(words[i+1]) >= self.min_word_length and
                words[i] not in ALL_STOPWORDS and
                words[i+1] not in ALL_STOPWORDS):
                bigram = f"{words[i]} {words[i+1]}"
                bigrams.append(bigram)

        bigram_counts = Counter(bigrams)

        # Combinar unigrams y bigrams
        all_keywords = []

        # Top unigrams
        for word, count in word_counts.most_common(top_n):
            all_keywords.append(word)

        # Top bigrams (si hay)
        for bigram, count in bigram_counts.most_common(max(5, top_n // 2)):
            if count >= 2:  # Solo bigramas que aparecen al menos 2 veces
                all_keywords.append(bigram)

        return all_keywords[:top_n]


def extract_keywords_from_db(conn, limit: int = 100, top_n: int = 50) -> List[Dict]:
    """
    Extrae keywords desde artículos en la base de datos

    Args:
        conn: Conexión a PostgreSQL
        limit: Máximo número de artículos a analizar
        top_n: Número de keywords a extraer

    Returns:
        Lista de keywords con scores
    """
    cursor = conn.cursor()

    # Obtener artículos recientes
    cursor.execute("""
        SELECT title, content
        FROM articles
        WHERE content IS NOT NULL
        AND LENGTH(content) > 200
        ORDER BY date_scraped DESC
        LIMIT %s
    """, (limit,))

    results = cursor.fetchall()
    cursor.close()

    if not results:
        return []

    titles = [row[0] or "" for row in results]
    contents = [row[1] for row in results]

    # Extraer keywords
    extractor = KeywordExtractor(min_word_length=4, ngram_range=(1, 2))
    keywords = extractor.extract_from_texts(
        texts=contents,
        titles=titles,
        top_n=top_n,
        min_df=2,
        max_df=0.7
    )

    return keywords


def get_keywords_dataframe(keywords: List[Dict]) -> pd.DataFrame:
    """
    Convierte lista de keywords a DataFrame de pandas

    Args:
        keywords: Lista de dicts con keywords

    Returns:
        DataFrame con columnas: keyword, score, count
    """
    if not keywords:
        return pd.DataFrame(columns=['keyword', 'score', 'count'])

    return pd.DataFrame(keywords)
