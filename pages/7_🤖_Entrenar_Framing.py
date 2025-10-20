"""
Página 7: Entrenar Modelo de Framing
Permite entrenar el clasificador de framing con artículos etiquetados
"""
import streamlit as st
import psycopg2
import os
from dotenv import load_dotenv
import sys
import pandas as pd
from sklearn.model_selection import train_test_split
import plotly.express as px
import plotly.graph_objects as go

# Agregar path para importar módulos
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.framing_analyzer import FramingAnalyzer, get_training_data_from_db, save_training_stats

load_dotenv()

st.set_page_config(
    page_title="Entrenar Framing",
    page_icon="🤖",
    layout="wide"
)

# Función para conectar a la base de datos
@st.cache_resource
def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST'),
        port=os.getenv('POSTGRES_PORT'),
        database=os.getenv('POSTGRES_DB'),
        user=os.getenv('POSTGRES_USER'),
        password=os.getenv('POSTGRES_PASSWORD')
    )

def get_training_stats(conn):
    """Obtiene estadísticas del dataset de entrenamiento"""
    cursor = conn.cursor()

    # Total etiquetados
    cursor.execute("SELECT COUNT(*) FROM training_framing")
    total = cursor.fetchone()[0]

    # Por categoría
    cursor.execute("""
        SELECT frame_label, COUNT(*) as count
        FROM training_framing
        GROUP BY frame_label
        ORDER BY count DESC
    """)
    by_label = cursor.fetchall()

    # Por periódico
    cursor.execute("""
        SELECT a.newspaper, COUNT(*) as count
        FROM training_framing tf
        JOIN articles a ON tf.article_id = a.id
        GROUP BY a.newspaper
        ORDER BY count DESC
    """)
    by_newspaper = cursor.fetchall()

    cursor.close()

    return {
        'total': total,
        'by_label': dict(by_label),
        'by_newspaper': dict(by_newspaper)
    }

def check_model_exists(model_path):
    """Verifica si existe un modelo entrenado"""
    return os.path.exists(os.path.join(model_path, 'config.json'))

# =====================
# INTERFAZ PRINCIPAL
# =====================

st.title("🤖 Entrenar Modelo de Framing")

st.markdown("""
Esta página permite entrenar el clasificador de framing usando los artículos etiquetados manualmente.
El modelo se basa en **BERT fine-tuned** para español.
""")

# Conectar a base de datos
try:
    conn = get_db_connection()
except Exception as e:
    st.error(f"❌ Error al conectar con la base de datos: {e}")
    st.stop()

# Obtener estadísticas
stats = get_training_stats(conn)

# =====================
# ESTADÍSTICAS DEL DATASET
# =====================

st.subheader("📊 Dataset de Entrenamiento")

col1, col2 = st.columns(2)

with col1:
    st.metric("Total Artículos Etiquetados", stats['total'])

    if stats['total'] < 100:
        st.warning(f"⚠️ Se recomiendan al menos 100 artículos etiquetados. Tienes {stats['total']}.")
    elif stats['total'] < 200:
        st.info(f"ℹ️ Tienes {stats['total']} artículos. Se recomiendan 200+ para mejores resultados.")
    else:
        st.success(f"✅ Tienes {stats['total']} artículos etiquetados. ¡Suficiente para entrenar!")

with col2:
    # Verificar balance de clases
    if stats['by_label']:
        counts = list(stats['by_label'].values())
        min_count = min(counts)
        max_count = max(counts)

        if max_count > min_count * 3:
            st.warning("⚠️ Dataset desbalanceado. Considera etiquetar más artículos de las categorías minoritarias.")
        else:
            st.success("✅ Dataset relativamente balanceado")
    else:
        st.info("ℹ️ No hay artículos etiquetados todavía")

# Mensaje si no hay datos
if stats['total'] == 0:
    st.warning("""
    ⚠️ No hay artículos etiquetados todavía.

    **Pasos para comenzar:**
    1. Ve a la página **"🏷️ Etiquetar Framing"** para etiquetar artículos manualmente
    2. Etiqueta al menos 100-200 artículos (50 por categoría mínimo)
    3. Regresa aquí para entrenar el modelo
    """)
    st.stop()

# Distribución por etiqueta
if stats['by_label']:
    st.markdown("**Distribución por Etiqueta:**")

    df_labels = pd.DataFrame([
        {'Etiqueta': label, 'Cantidad': count}
        for label, count in stats['by_label'].items()
    ])

    fig = px.bar(
        df_labels,
        x='Etiqueta',
        y='Cantidad',
        color='Etiqueta',
        title="Artículos por Etiqueta de Framing"
    )

    st.plotly_chart(fig, use_container_width=True)

# Distribución por periódico
if stats['by_newspaper']:
    st.markdown("**Distribución por Periódico:**")

    df_newspapers = pd.DataFrame([
        {'Periódico': newspaper, 'Cantidad': count}
        for newspaper, count in stats['by_newspaper'].items()
    ])

    fig = px.bar(
        df_newspapers,
        x='Periódico',
        y='Cantidad',
        title="Artículos Etiquetados por Periódico"
    )

    st.plotly_chart(fig, use_container_width=True)

st.divider()

# =====================
# CONFIGURACIÓN DE ENTRENAMIENTO
# =====================

st.subheader("⚙️ Configuración de Entrenamiento")

col1, col2, col3 = st.columns(3)

with col1:
    epochs = st.number_input("Épocas de entrenamiento", min_value=1, max_value=10, value=3)

with col2:
    batch_size = st.number_input("Batch size", min_value=4, max_value=32, value=8)

with col3:
    learning_rate = st.select_slider(
        "Learning rate",
        options=[1e-5, 2e-5, 3e-5, 5e-5],
        value=2e-5,
        format_func=lambda x: f"{x:.0e}"
    )

col1, col2 = st.columns(2)

with col1:
    val_split = st.slider("% Validación", min_value=10, max_value=30, value=15, step=5)

with col2:
    test_split = st.slider("% Test", min_value=10, max_value=30, value=15, step=5)

# Directorio del modelo
model_dir = st.text_input(
    "Directorio del modelo",
    value="models/framing_classifier"
)

# Verificar si existe modelo previo
model_exists = check_model_exists(model_dir)

if model_exists:
    st.info(f"ℹ️ Ya existe un modelo en `{model_dir}`. El entrenamiento lo sobrescribirá.")

st.divider()

# =====================
# ENTRENAMIENTO
# =====================

st.subheader("🚀 Entrenar Modelo")

# Validaciones
can_train = True
error_messages = []

if stats['total'] < 40:
    can_train = False
    error_messages.append(f"❌ Necesitas al menos 40 artículos etiquetados (tienes {stats['total']})")

if not stats['by_label'] or len(stats['by_label']) < 2:
    can_train = False
    error_messages.append("❌ Necesitas al menos 2 categorías diferentes de framing")

# Verificar que cada categoría tenga suficientes ejemplos
if stats['by_label']:
    for label, count in stats['by_label'].items():
        if count < 10:
            can_train = False
            error_messages.append(f"❌ La categoría '{label}' solo tiene {count} ejemplos (mínimo 10)")

if error_messages:
    for msg in error_messages:
        st.error(msg)
else:
    st.success("✅ El dataset cumple con los requisitos mínimos para entrenamiento")

# Botón de entrenamiento
if st.button("🚀 Iniciar Entrenamiento", type="primary", disabled=not can_train):

    if not can_train:
        st.error("No se puede entrenar el modelo. Revisa los errores arriba.")
        st.stop()

    # Crear directorio si no existe
    os.makedirs(model_dir, exist_ok=True)

    with st.spinner("Cargando datos de entrenamiento..."):
        # Cargar datos
        texts, labels, article_ids = get_training_data_from_db(conn)

        st.info(f"📚 Cargados {len(texts)} artículos para entrenamiento")

    # Calcular splits
    val_size = val_split / 100
    test_size = test_split / 100
    train_size = 1 - val_size - test_size

    st.info(f"📊 Splits: Train {train_size*100:.0f}% | Val {val_size*100:.0f}% | Test {test_size*100:.0f}%")

    # Dividir datos
    with st.spinner("Dividiendo dataset..."):
        # Primero separar test
        texts_temp, texts_test, labels_temp, labels_test = train_test_split(
            texts, labels,
            test_size=test_size,
            random_state=42,
            stratify=labels
        )

        # Luego separar train y validation
        val_size_adjusted = val_size / (1 - test_size)
        texts_train, texts_val, labels_train, labels_val = train_test_split(
            texts_temp, labels_temp,
            test_size=val_size_adjusted,
            random_state=42,
            stratify=labels_temp
        )

        st.success(f"✅ Train: {len(texts_train)} | Val: {len(texts_val)} | Test: {len(texts_test)}")

    # Inicializar modelo
    with st.spinner("Inicializando modelo BERT..."):
        analyzer = FramingAnalyzer()
        st.success("✅ Modelo BERT cargado")

    # Entrenar
    st.markdown("### 🏋️ Entrenando modelo...")

    progress_bar = st.progress(0)
    status_text = st.empty()

    try:
        # Entrenar modelo
        status_text.text("Entrenando... esto puede tardar varios minutos")

        metrics = analyzer.train(
            train_texts=texts_train,
            train_labels=labels_train,
            val_texts=texts_val,
            val_labels=labels_val,
            output_dir=model_dir,
            epochs=epochs,
            batch_size=batch_size,
            learning_rate=learning_rate
        )

        progress_bar.progress(100)
        status_text.text("✅ Entrenamiento completado")

        st.success("🎉 ¡Modelo entrenado exitosamente!")

        # Mostrar métricas de validación
        if 'validation' in metrics:
            st.subheader("📊 Métricas de Validación")

            col1, col2, col3, col4 = st.columns(4)

            val_metrics = metrics['validation']

            with col1:
                st.metric("Accuracy", f"{val_metrics.get('eval_accuracy', 0):.3f}")
            with col2:
                st.metric("F1-Score", f"{val_metrics.get('eval_f1', 0):.3f}")
            with col3:
                st.metric("Precision", f"{val_metrics.get('eval_precision', 0):.3f}")
            with col4:
                st.metric("Recall", f"{val_metrics.get('eval_recall', 0):.3f}")

        # Evaluar en conjunto de test
        st.subheader("🧪 Evaluación en Test Set")

        with st.spinner("Evaluando modelo en test set..."):
            # Cargar modelo entrenado
            trained_analyzer = FramingAnalyzer(model_path=model_dir)

            # Evaluar
            test_metrics = trained_analyzer.evaluate(texts_test, labels_test)

            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("Accuracy", f"{test_metrics['accuracy']:.3f}")
            with col2:
                st.metric("F1-Score", f"{test_metrics['f1']:.3f}")
            with col3:
                st.metric("Precision", f"{test_metrics['precision']:.3f}")
            with col4:
                st.metric("Recall", f"{test_metrics['recall']:.3f}")

        # Reporte detallado por clase
        st.markdown("**Métricas por Clase:**")

        report_df = pd.DataFrame(test_metrics['classification_report']).transpose()
        report_df = report_df.drop(['accuracy', 'macro avg', 'weighted avg'], errors='ignore')

        st.dataframe(
            report_df.style.format("{:.3f}"),
            use_container_width=True
        )

        # Guardar estadísticas
        training_stats = {
            'total_samples': len(texts),
            'train_samples': len(texts_train),
            'val_samples': len(texts_val),
            'test_samples': len(texts_test),
            'epochs': epochs,
            'batch_size': batch_size,
            'learning_rate': learning_rate,
            'validation_metrics': metrics.get('validation', {}),
            'test_metrics': {
                'accuracy': test_metrics['accuracy'],
                'f1': test_metrics['f1'],
                'precision': test_metrics['precision'],
                'recall': test_metrics['recall']
            },
            'label_distribution': stats['by_label']
        }

        save_training_stats(model_dir, training_stats)

        st.success(f"✅ Modelo guardado en `{model_dir}`")

    except Exception as e:
        st.error(f"❌ Error durante el entrenamiento: {e}")
        import traceback
        st.code(traceback.format_exc())

st.divider()

# =====================
# INFORMACIÓN DEL MODELO
# =====================

st.subheader("ℹ️ Información del Modelo")

if model_exists:
    st.success(f"✅ Modelo entrenado encontrado en `{model_dir}`")

    # Cargar estadísticas si existen
    stats_file = os.path.join(model_dir, 'training_stats.json')

    if os.path.exists(stats_file):
        import json
        with open(stats_file, 'r') as f:
            saved_stats = json.load(f)

        st.markdown("**Detalles del Último Entrenamiento:**")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Muestras de Entrenamiento", saved_stats.get('train_samples', 'N/A'))
        with col2:
            st.metric("Épocas", saved_stats.get('epochs', 'N/A'))
        with col3:
            test_acc = saved_stats.get('test_metrics', {}).get('accuracy', 0)
            st.metric("Accuracy (Test)", f"{test_acc:.3f}" if test_acc else 'N/A')

else:
    st.info(f"ℹ️ No se ha entrenado ningún modelo todavía en `{model_dir}`")

st.markdown("""
### 📝 Notas sobre el Entrenamiento

- **Modelo base**: BERT base español (`dccuchile/bert-base-spanish-wwm-uncased`)
- **Tiempo estimado**: 2-10 minutos dependiendo del hardware y tamaño del dataset
- **Requisitos de GPU**: Recomendado pero no obligatorio (CPU funciona pero más lento)
- **Overfitting**: Si las métricas de validación son mucho peores que las de entrenamiento, reduce las épocas
- **Underfitting**: Si ambas métricas son bajas, aumenta las épocas o el tamaño del dataset

### 🎯 Siguientes Pasos

1. Si el modelo tiene buen rendimiento (F1 > 0.7), ve a la página **"Análisis Framing"** para aplicarlo
2. Si el rendimiento es bajo, etiqueta más artículos y vuelve a entrenar
3. Experimenta con diferentes configuraciones de hiperparámetros
""")
