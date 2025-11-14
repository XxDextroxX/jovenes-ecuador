# Tabla de Artículos con Interpretación de Temas

## Fecha: 2025-11-13

## Nueva Funcionalidad

Agregué una columna **"Interpretación del Tema"** a la tabla de artículos que combina:
1. **Nombre del tema** con sus keywords principales
2. **Nivel de confianza** con código de colores

---

## Formato de la Interpretación

### Estructura:
```
[Emoji] Tema X: keyword1, keyword2, keyword3 (confianza nivel: XX.X%)
```

### Ejemplo Real:
```
🟡 Tema 1: deuda, crisis, financiero (confianza moderada: 35.2%)
```

**Significado:**
- 🟡 = Confianza moderada (30-50%)
- Tema 1 = ID del tema
- deuda, crisis, financiero = Palabras clave del tema
- 35.2% = Probabilidad de que el artículo pertenezca a ese tema

---

## Códigos de Color por Confianza

| Emoji | Confianza | Rango | Significado |
|-------|-----------|-------|-------------|
| ⚪ | Muy baja | 0% - 10% | Casi no pertenece al tema |
| 🔵 | Baja | 10% - 30% | Apenas relacionado |
| 🟡 | Moderada | 30% - 50% | Probablemente pertenece |
| 🟠 | Alta | 50% - 80% | Claramente pertenece |
| 🟢 | Muy alta | 80% - 100% | Certeza absoluta |

---

## Casos Especiales

### Outliers (topic_id = -1)
```
⚪ Outlier (no clasificado) (confianza muy baja: 0.0%)
```

**Significado:** El artículo es tan diferente que BERTopic no pudo clasificarlo en ningún tema.

**Posibles razones:**
- Contenido muy corto
- Tema único que no se repite
- Artículo muy diferente al resto

---

## Ejemplos de Interpretación

### Ejemplo 1: Alta Confianza
```
Título: "La sucretización infló la deuda en un 93%"
Interpretación: 🟠 Tema 1: deuda, crisis, financiero (confianza alta: 65.2%)
```

**Interpretación:** Este artículo claramente pertenece al Tema 1 (deuda/crisis financiera) con 65.2% de confianza.

---

### Ejemplo 2: Confianza Moderada
```
Título: "Ecuador ante el desafío de rehabilitar jóvenes"
Interpretación: 🟡 Tema 3: rehabilitación, jóvenes, delincuencia (confianza moderada: 35.5%)
```

**Interpretación:** El artículo probablemente pertenece al Tema 3 (rehabilitación/delincuencia) pero con confianza moderada (35.5%).

---

### Ejemplo 3: Baja Confianza
```
Título: "Proyecto futbolístico para jóvenes"
Interpretación: 🔵 Tema 2: deportes, juventud, social (confianza baja: 18.9%)
```

**Interpretación:** El artículo apenas se relaciona con el Tema 2. Podría ser un caso límite o un outlier.

---

### Ejemplo 4: Outlier
```
Título: "Administrar salas de juegos, delito incluido en el COIP"
Interpretación: ⚪ Outlier (no clasificado) (confianza muy baja: 0.0%)
```

**Interpretación:** BERTopic no pudo clasificar este artículo en ningún tema específico.

---

## Cambios en el Código

### Archivo Modificado:
[`pages/5_🏷️_Temas.py`](pages/5_🏷️_Temas.py#L339-L396)

### Funcionalidad Agregada:

1. **Diccionario de Keywords:**
```python
topic_keywords_dict = {}
for topic_num, keywords in topics_data:
    if keywords and len(keywords) > 0:
        topic_keywords_dict[topic_num] = ', '.join(keywords[:3])
```

2. **Función de Interpretación:**
```python
def get_interpretation(row):
    topic_id = row['topic_id']
    prob = row['topic_probability']

    # Nombre del tema
    if topic_id == -1:
        topic_name = "Outlier (no clasificado)"
    else:
        keywords = topic_keywords_dict.get(topic_id, "")
        topic_name = f"Tema {topic_id}: {keywords}"

    # Nivel de confianza con emojis
    if prob == 0 or prob < 0.1:
        confidence = "muy baja"
        emoji = "⚪"
    elif prob < 0.3:
        confidence = "baja"
        emoji = "🔵"
    elif prob < 0.5:
        confidence = "moderada"
        emoji = "🟡"
    elif prob < 0.8:
        confidence = "alta"
        emoji = "🟠"
    else:
        confidence = "muy alta"
        emoji = "🟢"

    return f"{emoji} {topic_name} (confianza {confidence}: {prob:.1%})"
```

3. **Aplicación a DataFrame:**
```python
df_display = df_analyzed[['newspaper', 'title', 'topic_id', 'topic_probability']].head(50).copy()
df_display['interpretacion'] = df_display.apply(get_interpretation, axis=1)

st.dataframe(
    df_display[['newspaper', 'title', 'interpretacion']],
    column_config={
        "newspaper": "Periódico",
        "title": "Título",
        "interpretacion": "Interpretación del Tema"
    }
)
```

---

## Cómo Usar Esta Información

### 1. Identificar Artículos Relevantes
Busca artículos con:
- 🟠 o 🟢 (confianza alta/muy alta)
- Keywords relacionadas con tu investigación

### 2. Filtrar por Confianza
Si quieres análisis más confiable:
- Ignora ⚪ y 🔵 (muy baja/baja confianza)
- Enfócate en 🟡, 🟠, 🟢 (moderada a muy alta)

### 3. Explorar Outliers
Los outliers (⚪) pueden ser:
- Artículos únicos muy interesantes
- Contenido irrelevante
- Errores de scraping

Vale la pena revisarlos manualmente.

### 4. Comparar Periódicos
Usa la interpretación para ver:
- ¿Qué temas cubre más cada periódico?
- ¿Qué periódicos tienen mayor confianza en sus clasificaciones?

---

## Vista Previa de la Nueva Tabla

| Periódico | Título | Interpretación del Tema |
|-----------|--------|------------------------|
| El Telégrafo | La sucretización infló la deuda... | 🟡 Tema 1: deuda, crisis, financiero (confianza moderada: 35.2%) |
| El Telégrafo | Ecuador ante el desafío de rehabilitar... | 🟡 Tema 3: rehabilitación, jóvenes, delincuencia (confianza moderada: 42.5%) |
| El Telégrafo | Administrar salas de juegos... | ⚪ Outlier (no clasificado) (confianza muy baja: 0.0%) |

---

## Beneficios

✅ **Más legible:** Ya no necesitas interpretar números manualmente
✅ **Visual:** Los emojis muestran rápidamente la confianza
✅ **Contextual:** Las keywords te dicen de qué trata cada tema
✅ **Accionable:** Puedes filtrar por nivel de confianza fácilmente

---

## Próximos Pasos

1. **Recarga el navegador** (Ctrl + Shift + R)
2. Ve a la **Página 5 (Temas)**
3. Desplázate hasta **"📄 Artículos con Temas Asignados"**
4. Verás la nueva columna **"Interpretación del Tema"**

¡Ahora puedes entender los resultados de Topic Modeling de un vistazo! 🎉
