"""
Módulo de Topic Modeling con BERTopic
Identifica temas latentes en los artículos
"""

from bertopic import BERTopic
from sklearn.feature_extraction.text import CountVectorizer
import pandas as pd
import re


class TopicAnalyzer:
    """Analizador de temas usando BERTopic"""

    def __init__(self, n_topics=8, language="spanish", min_topic_size=3):
        """
        Inicializa el modelo de topic modeling

        Args:
            n_topics: Número de temas a extraer (None = automático)
            language: Idioma para stopwords
            min_topic_size: Mínimo de documentos por tema
        """
        print(f"Inicializando BERTopic con {n_topics} temas...")

        # Vectorizer con stopwords en español
        vectorizer_model = CountVectorizer(
            ngram_range=(1, 2),
            stop_words=self._get_spanish_stopwords(),
            min_df=1,  # Cambiado de 2 a 1 para datasets pequeños
            max_df=0.95
        )

        # Inicializar BERTopic con configuración para datasets pequeños
        self.topic_model = BERTopic(
            language=language,
            nr_topics=n_topics,
            min_topic_size=min_topic_size,
            vectorizer_model=vectorizer_model,
            verbose=True,
            calculate_probabilities=True
        )

        self.is_fitted = False
        self.n_topics = n_topics
        self.min_topic_size = min_topic_size
        print("✓ BERTopic inicializado")

    def _get_spanish_stopwords(self):
        """Retorna stopwords en español"""
        return [
            'el', 'la', 'de', 'que', 'y', 'a', 'en', 'un', 'ser', 'se', 'no',
            'haber', 'por', 'con', 'su', 'para', 'como', 'estar', 'tener',
            'le', 'lo', 'todo', 'pero', 'más', 'hacer', 'o', 'poder', 'decir',
            'este', 'ir', 'otro', 'ese', 'la', 'si', 'me', 'ya', 'ver', 'porque',
            'dar', 'cuando', 'él', 'muy', 'sin', 'vez', 'mucho', 'saber', 'qué',
            'sobre', 'mi', 'alguno', 'mismo', 'yo', 'también', 'hasta', 'año',
            'dos', 'querer', 'entre', 'así', 'primero', 'desde', 'grande', 'eso',
            'ni', 'nos', 'llegar', 'pasar', 'tiempo', 'ella', 'tanto', 'sus',
            'les', 'algo', 'pues', 'fue', 'han', 'son', 'del', 'los', 'las',
            'uno', 'una', 'unos', 'unas', 'al', 'esta', 'estos', 'estas'
        ]

    def _preprocess_text(self, text):
        """Limpia y prepara el texto"""
        if not text or pd.isna(text):
            return ""

        # Convertir a minúsculas
        text = text.lower()

        # Eliminar URLs
        text = re.sub(r'http\S+|www\S+', '', text)

        # Eliminar caracteres especiales pero mantener espacios
        text = re.sub(r'[^a-záéíóúñü\s]', ' ', text)

        # Eliminar espacios múltiples
        text = ' '.join(text.split())

        return text

    def fit_transform(self, documents):
        """
        Entrena el modelo y asigna temas a documentos

        Args:
            documents: Lista de textos

        Returns:
            topics: Lista de IDs de temas asignados
            probabilities: Probabilidades de asignación
        """
        print(f"Entrenando BERTopic con {len(documents)} documentos...")

        # Preprocesar
        clean_docs = [self._preprocess_text(doc) for doc in documents]

        # Filtrar documentos vacíos
        valid_indices = [i for i, doc in enumerate(clean_docs) if len(doc) > 20]
        valid_docs = [clean_docs[i] for i in valid_indices]

        # Validar cantidad mínima
        min_required = max(10, self.min_topic_size * 3)
        if len(valid_docs) < min_required:
            raise ValueError(f"Se necesitan al menos {min_required} documentos válidos. Tienes {len(valid_docs)}. "
                           f"Scrapea más artículos o reduce min_topic_size.")

        # Ajustar nr_topics si hay pocos documentos
        max_topics = len(valid_docs) // self.min_topic_size
        if self.n_topics and self.n_topics > max_topics:
            print(f"⚠️ Ajustando número de temas de {self.n_topics} a {max_topics} (basado en cantidad de docs)")
            self.topic_model.nr_topics = max_topics

        # Entrenar
        topics, probabilities = self.topic_model.fit_transform(valid_docs)

        self.is_fitted = True

        print(f"✓ Modelo entrenado. Temas encontrados: {len(set(topics))}")

        # Mapear resultados a índices originales
        full_topics = [-1] * len(documents)
        full_probs = [0.0] * len(documents)

        for i, orig_idx in enumerate(valid_indices):
            full_topics[orig_idx] = topics[i]
            full_probs[orig_idx] = probabilities[i]

        return full_topics, full_probs

    def get_topic_info(self):
        """
        Obtiene información sobre los temas identificados

        Returns:
            DataFrame con información de temas
        """
        if not self.is_fitted:
            raise ValueError("El modelo no ha sido entrenado aún")

        return self.topic_model.get_topic_info()

    def get_topic_keywords(self, topic_id, top_n=10):
        """
        Obtiene las palabras clave de un tema específico

        Args:
            topic_id: ID del tema
            top_n: Número de palabras clave

        Returns:
            Lista de tuplas (palabra, score)
        """
        if not self.is_fitted:
            raise ValueError("El modelo no ha sido entrenado aún")

        return self.topic_model.get_topic(topic_id)[:top_n]

    def get_all_topics_keywords(self, top_n=10):
        """
        Obtiene keywords de todos los temas

        Returns:
            Dict {topic_id: [(keyword, score), ...]}
        """
        if not self.is_fitted:
            raise ValueError("El modelo no ha sido entrenado aún")

        all_topics = {}
        topic_info = self.get_topic_info()

        for topic_id in topic_info['Topic']:
            if topic_id != -1:  # -1 es el tema de outliers
                keywords = self.get_topic_keywords(topic_id, top_n)
                all_topics[topic_id] = keywords

        return all_topics

    def get_representative_docs(self, topic_id, n_docs=5):
        """
        Obtiene documentos representativos de un tema

        Args:
            topic_id: ID del tema
            n_docs: Número de documentos

        Returns:
            Lista de documentos representativos
        """
        if not self.is_fitted:
            raise ValueError("El modelo no ha sido entrenado aún")

        return self.topic_model.get_representative_docs(topic_id)[:n_docs]


def analyze_topics(documents, n_topics=8):
    """
    Función helper para análisis rápido

    Args:
        documents: Lista de textos
        n_topics: Número de temas

    Returns:
        analyzer: Objeto TopicAnalyzer entrenado
        topics: Lista de temas asignados
        probabilities: Probabilidades
    """
    analyzer = TopicAnalyzer(n_topics=n_topics)
    topics, probabilities = analyzer.fit_transform(documents)

    return analyzer, topics, probabilities


if __name__ == "__main__":
    # Test
    test_docs = [
        "Los jóvenes fueron estafados con criptomonedas y bitcoin",
        "Préstamos informales gota a gota afectan a estudiantes",
        "Apuestas online generan adicción en la juventud",
        "Pirámides financieras esquema ponzi defraudan millones",
        "Educación financiera es clave para prevenir estafas"
    ] * 5  # Repetir para tener suficientes docs

    analyzer, topics, probs = analyze_topics(test_docs, n_topics=3)

    print("\nTemas identificados:")
    print(analyzer.get_topic_info())

    print("\nKeywords por tema:")
    for topic_id, keywords in analyzer.get_all_topics_keywords(5).items():
        print(f"\nTema {topic_id}:")
        for word, score in keywords:
            print(f"  - {word}: {score:.3f}")
