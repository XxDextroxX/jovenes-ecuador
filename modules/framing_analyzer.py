"""
Módulo de análisis de framing para clasificar artículos periodísticos
según marcos narrativos (Victimización vs Responsabilidad)
"""
import os
import torch
import numpy as np
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    TrainingArguments,
    Trainer,
    DataCollatorWithPadding
)
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, classification_report
from typing import List, Dict, Tuple
import json

class FramingAnalyzer:
    """
    Clasificador de framing basado en BERT fine-tuned

    Marcos soportados:
    - victimization: Enfatiza sufrimiento, injusticia, aspectos emocionales
    - responsibility: Enfatiza causas, responsables, soluciones, accountability
    - both: Contiene ambos marcos
    - none: No se identifica un marco claro
    """

    def __init__(self, model_path: str = None):
        """
        Inicializa el analizador de framing

        Args:
            model_path: Ruta al modelo fine-tuned. Si None, usa modelo base.
        """
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

        # Mapeo de etiquetas
        self.label2id = {
            'victimization': 0,
            'responsibility': 1,
            'both': 2,
            'none': 3
        }
        self.id2label = {v: k for k, v in self.label2id.items()}

        if model_path and os.path.exists(model_path):
            # Cargar modelo fine-tuned
            self.tokenizer = AutoTokenizer.from_pretrained(model_path)
            self.model = AutoModelForSequenceClassification.from_pretrained(model_path)
            print(f"✅ Modelo cargado desde {model_path}")
        else:
            # Usar modelo base español
            model_name = "dccuchile/bert-base-spanish-wwm-uncased"
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.model = AutoModelForSequenceClassification.from_pretrained(
                model_name,
                num_labels=4,
                id2label=self.id2label,
                label2id=self.label2id
            )
            print(f"✅ Modelo base cargado: {model_name}")

        self.model.to(self.device)
        self.model.eval()

    def predict(self, text: str, title: str = "") -> Dict:
        """
        Predice el framing de un artículo

        Args:
            text: Contenido del artículo
            title: Título del artículo (opcional)

        Returns:
            Dict con 'frame' (str) y 'confidence' (float)
        """
        # Combinar título y contenido
        full_text = f"{title} {text}" if title else text

        # Truncar a 512 tokens
        inputs = self.tokenizer(
            full_text,
            truncation=True,
            max_length=512,
            padding=True,
            return_tensors='pt'
        )

        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        with torch.no_grad():
            outputs = self.model(**inputs)
            logits = outputs.logits
            probabilities = torch.softmax(logits, dim=1)
            predicted_class = torch.argmax(probabilities, dim=1).item()
            confidence = probabilities[0][predicted_class].item()

        frame = self.id2label[predicted_class]

        return {
            'frame': frame,
            'confidence': confidence,
            'probabilities': {
                self.id2label[i]: probabilities[0][i].item()
                for i in range(len(self.id2label))
            }
        }

    def predict_batch(self, texts: List[str], titles: List[str] = None) -> List[Dict]:
        """
        Predice el framing de múltiples artículos

        Args:
            texts: Lista de contenidos
            titles: Lista de títulos (opcional)

        Returns:
            Lista de dicts con predicciones
        """
        if titles is None:
            titles = [""] * len(texts)

        results = []
        batch_size = 8

        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i+batch_size]
            batch_titles = titles[i:i+batch_size]

            # Combinar títulos y contenidos
            full_texts = [
                f"{title} {text}" if title else text
                for title, text in zip(batch_titles, batch_texts)
            ]

            # Tokenizar
            inputs = self.tokenizer(
                full_texts,
                truncation=True,
                max_length=512,
                padding=True,
                return_tensors='pt'
            )

            inputs = {k: v.to(self.device) for k, v in inputs.items()}

            with torch.no_grad():
                outputs = self.model(**inputs)
                logits = outputs.logits
                probabilities = torch.softmax(logits, dim=1)
                predicted_classes = torch.argmax(probabilities, dim=1)

            # Procesar resultados del batch
            for j in range(len(batch_texts)):
                predicted_class = predicted_classes[j].item()
                confidence = probabilities[j][predicted_class].item()
                frame = self.id2label[predicted_class]

                results.append({
                    'frame': frame,
                    'confidence': confidence,
                    'probabilities': {
                        self.id2label[k]: probabilities[j][k].item()
                        for k in range(len(self.id2label))
                    }
                })

        return results

    def train(
        self,
        train_texts: List[str],
        train_labels: List[str],
        val_texts: List[str] = None,
        val_labels: List[str] = None,
        output_dir: str = "models/framing_classifier",
        epochs: int = 3,
        batch_size: int = 8,
        learning_rate: float = 2e-5
    ) -> Dict:
        """
        Fine-tunea el modelo con datos etiquetados

        Args:
            train_texts: Textos de entrenamiento
            train_labels: Etiquetas de entrenamiento
            val_texts: Textos de validación (opcional)
            val_labels: Etiquetas de validación (opcional)
            output_dir: Directorio para guardar el modelo
            epochs: Número de épocas
            batch_size: Tamaño del batch
            learning_rate: Learning rate

        Returns:
            Dict con métricas de entrenamiento
        """
        # Convertir etiquetas a IDs
        train_label_ids = [self.label2id[label] for label in train_labels]

        # Tokenizar datos de entrenamiento
        train_encodings = self.tokenizer(
            train_texts,
            truncation=True,
            max_length=512,
            padding=True
        )

        # Crear dataset de entrenamiento
        train_dataset = FramingDataset(train_encodings, train_label_ids)

        # Dataset de validación si se proporciona
        val_dataset = None
        if val_texts and val_labels:
            val_label_ids = [self.label2id[label] for label in val_labels]
            val_encodings = self.tokenizer(
                val_texts,
                truncation=True,
                max_length=512,
                padding=True
            )
            val_dataset = FramingDataset(val_encodings, val_label_ids)

        # Configurar entrenamiento
        training_args = TrainingArguments(
            output_dir=output_dir,
            num_train_epochs=epochs,
            per_device_train_batch_size=batch_size,
            per_device_eval_batch_size=batch_size,
            learning_rate=learning_rate,
            weight_decay=0.01,
            logging_dir=f'{output_dir}/logs',
            logging_steps=10,
            eval_strategy="epoch" if val_dataset else "no",
            save_strategy="epoch",
            load_best_model_at_end=True if val_dataset else False,
            metric_for_best_model="f1" if val_dataset else None,
            warmup_steps=100,
            save_total_limit=2
        )

        # Función para calcular métricas
        def compute_metrics(eval_pred):
            predictions, labels = eval_pred
            predictions = np.argmax(predictions, axis=1)

            return {
                'accuracy': accuracy_score(labels, predictions),
                'f1': f1_score(labels, predictions, average='weighted'),
                'precision': precision_score(labels, predictions, average='weighted'),
                'recall': recall_score(labels, predictions, average='weighted')
            }

        # Crear Trainer
        trainer = Trainer(
            model=self.model,
            args=training_args,
            train_dataset=train_dataset,
            eval_dataset=val_dataset,
            compute_metrics=compute_metrics,
            data_collator=DataCollatorWithPadding(tokenizer=self.tokenizer)
        )

        # Entrenar
        print("🚀 Iniciando entrenamiento...")
        train_result = trainer.train()

        # Guardar modelo
        trainer.save_model(output_dir)
        self.tokenizer.save_pretrained(output_dir)
        print(f"✅ Modelo guardado en {output_dir}")

        # Evaluar en conjunto de validación
        metrics = {}
        if val_dataset:
            eval_result = trainer.evaluate()
            metrics['validation'] = eval_result
            print(f"\n📊 Métricas de validación:")
            for key, value in eval_result.items():
                print(f"   {key}: {value:.4f}")

        metrics['training'] = {
            'train_loss': train_result.training_loss,
            'epochs': epochs
        }

        return metrics

    def evaluate(self, test_texts: List[str], test_labels: List[str]) -> Dict:
        """
        Evalúa el modelo en un conjunto de test

        Args:
            test_texts: Textos de test
            test_labels: Etiquetas de test

        Returns:
            Dict con métricas de evaluación
        """
        predictions = self.predict_batch(test_texts)
        predicted_labels = [pred['frame'] for pred in predictions]

        # Calcular métricas
        accuracy = accuracy_score(test_labels, predicted_labels)
        f1 = f1_score(test_labels, predicted_labels, average='weighted')
        precision = precision_score(test_labels, predicted_labels, average='weighted')
        recall = recall_score(test_labels, predicted_labels, average='weighted')

        # Report detallado
        report = classification_report(
            test_labels,
            predicted_labels,
            target_names=list(self.label2id.keys()),
            output_dict=True
        )

        metrics = {
            'accuracy': accuracy,
            'f1': f1,
            'precision': precision,
            'recall': recall,
            'classification_report': report
        }

        return metrics


class FramingDataset(torch.utils.data.Dataset):
    """Dataset personalizado para entrenamiento de framing"""

    def __init__(self, encodings, labels):
        self.encodings = encodings
        self.labels = labels

    def __getitem__(self, idx):
        item = {key: torch.tensor(val[idx]) for key, val in self.encodings.items()}
        item['labels'] = torch.tensor(self.labels[idx])
        return item

    def __len__(self):
        return len(self.labels)


def get_training_data_from_db(conn) -> Tuple[List[str], List[str], List[int]]:
    """
    Obtiene datos de entrenamiento etiquetados desde la base de datos

    Args:
        conn: Conexión a PostgreSQL

    Returns:
        Tupla de (textos, etiquetas, article_ids)
    """
    cursor = conn.cursor()

    query = """
        SELECT
            a.id,
            COALESCE(a.title || ' ' || a.content, a.content) as text,
            tf.frame_label
        FROM training_framing tf
        JOIN articles a ON tf.article_id = a.id
        WHERE a.content IS NOT NULL
        AND LENGTH(a.content) > 100
        ORDER BY tf.labeled_at DESC
    """

    cursor.execute(query)
    results = cursor.fetchall()
    cursor.close()

    article_ids = [row[0] for row in results]
    texts = [row[1] for row in results]
    labels = [row[2] for row in results]

    return texts, labels, article_ids


def save_training_stats(output_dir: str, stats: Dict):
    """Guarda estadísticas de entrenamiento en archivo JSON"""
    stats_path = os.path.join(output_dir, 'training_stats.json')
    with open(stats_path, 'w', encoding='utf-8') as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)
    print(f"📊 Estadísticas guardadas en {stats_path}")
