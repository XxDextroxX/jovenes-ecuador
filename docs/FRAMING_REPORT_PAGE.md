# Nueva Página: Reporte de Framing

## Fecha: 2025-11-13

## Descripción

Creé la **Página 8: 📊 Reporte Framing** que muestra un análisis visual completo de los 54 artículos que ya tienes etiquetados.

---

## ¿Qué Incluye Esta Página?

### 1. 📈 Estadísticas Generales
- Total de artículos etiquetados
- Confianza promedio de las etiquetas
- Frame más común
- Número de periódicos analizados

### 2. 🎯 Distribución de Frames
**Gráfico de Barras:**
- Muestra cuántos artículos hay por cada tipo de frame
- 🔴 Victimización
- 🔵 Responsabilidad
- 🟣 Mixto
- ⚪ Ninguno

**Gráfico de Pastel:**
- Proporción visual de cada frame
- Fácil de ver qué frame predomina

### 3. 📰 Frames por Periódico
**Gráfico de Barras Apiladas:**
- Compara qué frames usa cada periódico
- Identifica sesgos por medio de comunicación

**Tabla de Resumen:**
- Total de artículos por periódico
- Confianza promedio de cada periódico

### 4. 🎯 Distribución de Confianza
**Histograma:**
- Muestra cómo se distribuyen los niveles de confianza
- Identifica si las etiquetas son confiables

**Box Plot:**
- Compara la confianza entre diferentes frames
- Detecta outliers

### 5. 🔍 Explorar Artículos por Frame
**Filtros Interactivos:**
- Filtrar por tipo de frame
- Filtrar por periódico
- Filtrar por confianza mínima

**Tabla de Resultados:**
- Lista de artículos filtrados
- Muestra frame, confianza y cantidad de palabras

### 6. 📅 Evolución Temporal
- Gráfico de líneas mostrando cómo han evolucionado los frames en el tiempo
- Solo si los artículos tienen fechas de publicación

### 7. 💡 Insights Principales
**Análisis Automático:**
- Cuántos artículos de victimización vs responsabilidad
- Qué periódico tiene más de cada frame
- Ratio de victimización/responsabilidad
- Conclusión automática sobre el sesgo mediático

---

## Cómo Usarlo

### Paso 1: Abre la Nueva Página
1. Recarga tu navegador (Ctrl + Shift + R)
2. En la barra lateral, busca: **"📊 Reporte Framing"**
3. Click en esa página

### Paso 2: Explora las Visualizaciones
- Desplázate hacia abajo para ver todos los gráficos
- Cada sección tiene un título claro

### Paso 3: Usa los Filtros
En la sección "🔍 Explorar Artículos por Frame":
1. Selecciona un frame específico (ej: Victimización)
2. Selecciona un periódico (ej: El Telégrafo)
3. Ajusta la confianza mínima (ej: 30%)
4. Ve los artículos que cumplen esos criterios

### Paso 4: Lee los Insights
Al final de la página:
- Verás cuántos artículos de victimización hay
- Verás cuántos de responsabilidad
- Verás si hay un sesgo claro en los medios

---

## Ejemplo de Insights

Si tienes:
- 37 artículos de "Ninguno"
- 10 artículos de "Victimización"
- 6 artículos de "Responsabilidad"
- 1 artículo "Mixto"

**La página te dirá:**
```
📌 Los medios presentan a los jóvenes como víctimas 1.7x más que como responsables.
```

---

## Diferencia con Otras Páginas

| Página | Función |
|--------|---------|
| **Página 6 - Etiquetar Framing** | Etiquetar artículos nuevos |
| **Página 7 - Análisis Framing** | Entrenar modelo ML (requiere 100+ artículos) |
| **Página 8 - Reporte Framing** | ✅ **VER resultados de artículos etiquetados** |

---

## Tecnologías Usadas

- **Streamlit:** Framework web
- **Plotly:** Gráficos interactivos
- **Pandas:** Análisis de datos
- **PostgreSQL:** Base de datos

---

## Archivo Creado

**Ruta:** [`pages/8_📊_Reporte_Framing.py`](pages/8_📊_Reporte_Framing.py)

**Líneas de código:** ~400 líneas

---

## Beneficios

✅ **Visual:** Gráficos claros y coloridos
✅ **Interactivo:** Filtros para explorar datos
✅ **Automático:** Insights calculados automáticamente
✅ **Completo:** Todas las métricas en un solo lugar
✅ **Exportable:** Puedes hacer screenshots de los gráficos

---

## Próximos Pasos

1. **Recarga el navegador**
2. **Abre "📊 Reporte Framing"**
3. **Explora tus datos**
4. **Toma screenshots de los gráficos para tu tesis**

---

## Capturas de Pantalla Esperadas

### Vista General
Verás:
- 4 métricas en la parte superior
- Gráfico de barras de distribución
- Gráfico de pastel de proporción

### Filtros
Podrás:
- Seleccionar frame específico
- Filtrar por periódico
- Ajustar confianza mínima
- Ver tabla filtrada

### Insights
Al final:
- Métricas de victimización
- Métricas de responsabilidad
- Análisis de ratio
- Conclusión automática

---

## Preguntas que Responde Esta Página

1. ¿Cuántos artículos tengo etiquetados?
   → **Métrica en la parte superior**

2. ¿Qué frame es más común?
   → **Gráfico de barras + métrica**

3. ¿Hay diferencias entre periódicos?
   → **Gráfico "Frames por Periódico"**

4. ¿Las etiquetas son confiables?
   → **Histograma de confianza**

5. ¿Los jóvenes son presentados más como víctimas o responsables?
   → **Insights principales al final**

6. ¿Qué artículos específicos tienen frame de victimización?
   → **Filtros + tabla**

7. ¿Cómo ha evolucionado esto en el tiempo?
   → **Gráfico de evolución temporal**

---

## Esto es Exactamente lo que Necesitabas

✅ No necesitas entrenar modelo ML
✅ No necesitas más artículos
✅ Solo necesitas ver tus 54 artículos ya etiquetados
✅ **Esta página hace exactamente eso**

---

**Recarga tu navegador ahora y abre "📊 Reporte Framing"** 🎉
