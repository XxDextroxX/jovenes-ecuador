"""
Página 4: Comparación de Modelos de Etiquetado
Compara las etiquetas asignadas por los 4 modelos (Perplexity, Xiaomi, Nvidia, Mistral)
y permite comparar modelos automáticos vs etiquetado manual.
"""

import streamlit as st
import psycopg2
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="Comparación de Modelos",
    page_icon="📊",
    layout="wide"
)


def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'postgres'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'newsdb'),
        user=os.getenv('POSTGRES_USER', 'newsuser'),
        password=os.getenv('POSTGRES_PASSWORD', 'newspass123')
    )


@st.cache_data(ttl=300)
def load_comparison_data():
    """Carga artículos analizados por al menos 2 modelos"""
    conn = get_db_connection()
    query = """
        SELECT
            a.id, a.newspaper, a.title, a.date_published, a.word_count,
            a.exploitation_type as perplexity_type,
            a.exploitation_confidence as perplexity_confidence,
            a.exploitation_justification as perplexity_justification,
            a.exploitation_xiaomi_type as xiaomi_type,
            a.exploitation_xiaomi_confidence as xiaomi_confidence,
            a.exploitation_xiaomi_justification as xiaomi_justification,
            a.exploitation_nvidia_type as nvidia_type,
            a.exploitation_nvidia_confidence as nvidia_confidence,
            a.exploitation_nvidia_justification as nvidia_justification,
            a.exploitation_allen_type as mistral_type,
            a.exploitation_allen_confidence as mistral_confidence,
            a.exploitation_allen_justification as mistral_justification,
            a.manual_label,
            (CASE WHEN a.exploitation_analyzed THEN 1 ELSE 0 END +
             CASE WHEN a.exploitation_xiaomi_analyzed THEN 1 ELSE 0 END +
             CASE WHEN a.exploitation_nvidia_analyzed THEN 1 ELSE 0 END +
             CASE WHEN a.exploitation_allen_analyzed THEN 1 ELSE 0 END) as models_count
        FROM articles a
        WHERE a.content IS NOT NULL
        AND (
            (CASE WHEN a.exploitation_analyzed THEN 1 ELSE 0 END +
             CASE WHEN a.exploitation_xiaomi_analyzed THEN 1 ELSE 0 END +
             CASE WHEN a.exploitation_nvidia_analyzed THEN 1 ELSE 0 END +
             CASE WHEN a.exploitation_allen_analyzed THEN 1 ELSE 0 END) >= 2
        )
        ORDER BY a.date_scraped DESC
    """
    df = pd.read_sql(query, conn)
    conn.close()
    return df


@st.cache_data(ttl=300)
def load_manual_comparison_data():
    """Carga artículos que tienen etiqueta manual - columnas mínimas para rendimiento"""
    conn = get_db_connection()
    query = """
        SELECT
            a.id, a.newspaper, a.title, a.word_count,
            a.manual_label,
            a.exploitation_type          as perplexity_type,
            a.exploitation_analyzed      as perplexity_analyzed,
            a.exploitation_xiaomi_type   as xiaomi_type,
            a.exploitation_xiaomi_analyzed as xiaomi_analyzed,
            a.exploitation_nvidia_type   as nvidia_type,
            a.exploitation_nvidia_analyzed as nvidia_analyzed,
            a.exploitation_allen_type    as mistral_type,
            a.exploitation_allen_analyzed as mistral_analyzed
        FROM articles a
        WHERE a.content IS NOT NULL
          AND a.manual_label IS NOT NULL
        ORDER BY a.id
    """
    df = pd.read_sql(query, conn)
    conn.close()
    # Forzar booleano para las columnas analyzed
    for col in ['perplexity_analyzed', 'xiaomi_analyzed', 'nvidia_analyzed', 'mistral_analyzed']:
        df[col] = df[col].fillna(False).astype(bool)
    return df


@st.cache_data(ttl=300)
def compute_accuracy_data(df_json):
    """Calcula accuracy de cada modelo vs manual (recibe JSON para ser cacheable)"""
    df = pd.read_json(df_json, orient='split')
    model_cols = {
        'Perplexity': ('perplexity_type', 'perplexity_analyzed'),
        'Xiaomi':     ('xiaomi_type',     'xiaomi_analyzed'),
        'Nvidia':     ('nvidia_type',     'nvidia_analyzed'),
        'Mistral':    ('mistral_type',    'mistral_analyzed'),
    }
    label_order   = ['investment_fraud', 'online_loan', 'gambling', 'none']
    label_display = {
        'investment_fraud': 'Fraude Inversión',
        'online_loan':      'Préstamos Online',
        'gambling':         'Apuestas Online',
        'none':             'Ninguno',
    }

    accuracy_rows = []
    heatmap_rows  = []

    for model_name, (type_col, analyzed_col) in model_cols.items():
        df_both = df[df[analyzed_col] & df[type_col].notna()].copy()
        n = len(df_both)
        if n > 0:
            correct  = int((df_both['manual_label'] == df_both[type_col]).sum())
            accuracy = round(correct / n * 100, 1)
            accuracy_rows.append({
                'Modelo': model_name, 'Artículos': n,
                'Correctos': correct, 'Accuracy (%)': accuracy
            })
        for lbl in label_order:
            df_lbl = df_both[df_both['manual_label'] == lbl]
            if len(df_lbl) > 0:
                pct = round(float((df_lbl[type_col] == lbl).sum()) / len(df_lbl) * 100, 1)
            else:
                pct = None
            heatmap_rows.append({
                'Modelo': model_name,
                'Etiqueta': label_display.get(lbl, lbl),
                'Accuracy': pct
            })

    return pd.DataFrame(accuracy_rows), pd.DataFrame(heatmap_rows)


# ──────────────────────────────────────────────
type_labels = {
    'online_loan':      '🏦 Préstamos Online',
    'gambling':         '🎰 Apuestas Online',
    'investment_fraud': '💰 Fraude de Inversión',
    'in_game_purchase': '🎮 Compras en Juegos',
    'multiple':         '🔀 Múltiple',
    'none':             '⚪ Ninguno',
}

label_order   = ['investment_fraud', 'online_loan', 'gambling', 'none']
label_display = {
    'investment_fraud': 'Fraude Inversión',
    'online_loan':      'Préstamos Online',
    'gambling':         'Apuestas Online',
    'none':             'Ninguno',
}
label_colors = {
    'Fraude Inversión': '#EF553B',
    'Préstamos Online': '#636EFA',
    'Apuestas Online':  '#FECB52',
    'Ninguno':          '#B6B6B6',
}

model_cols = {
    'Perplexity': ('perplexity_type', 'perplexity_analyzed'),
    'Xiaomi':     ('xiaomi_type',     'xiaomi_analyzed'),
    'Nvidia':     ('nvidia_type',     'nvidia_analyzed'),
    'Mistral':    ('mistral_type',    'mistral_analyzed'),
}

# ──────────────────────────────────────────────
st.title("📊 Comparación de Modelos de Etiquetado")
st.markdown("Compara las etiquetas de **Perplexity**, **Xiaomi**, **Nvidia** y **Mistral**")
st.markdown("---")

tab1, tab2 = st.tabs(["🤖 Entre Modelos", "🆚 Modelos vs Etiqueta Manual"])

# ══════════════════════════════════════════════
# TAB 1 – Comparación entre modelos
# ══════════════════════════════════════════════
with tab1:
    with st.spinner("Cargando datos..."):
        df = load_comparison_data()

    if df.empty:
        st.warning("⚠️ No hay artículos analizados por al menos 2 modelos")
        st.info("💡 Ve a la **Página 3 - Etiquetar OpenRouter** o **Página 10 - Etiquetar Exploitation**")
    else:
        # ── Métricas ──
        st.header("📈 Estadísticas Generales")
        c1, c2, c3, c4 = st.columns(4)
        all_4 = len(df[df['models_count'] == 4])
        with c1: st.metric("Total Artículos", len(df))
        with c2: st.metric("Analizados 4 modelos", all_4)

        with c3:
            if all_4 > 0:
                df4 = df[df['models_count'] == 4]
                conc = df4[
                    (df4['perplexity_type'] == df4['xiaomi_type']) &
                    (df4['perplexity_type'] == df4['nvidia_type']) &
                    (df4['perplexity_type'] == df4['mistral_type'])
                ]
                st.metric("Concordancia Total",
                          f"{round(len(conc)/all_4*100,1)}%",
                          f"{len(conc)}/{all_4}")
            else:
                st.metric("Concordancia Total", "N/A")

        with c4:
            confs = []
            for col in ['perplexity_confidence', 'xiaomi_confidence',
                        'nvidia_confidence', 'mistral_confidence']:
                confs.extend(df[col].dropna().tolist())
            st.metric("Confianza Promedio",
                      f"{round(sum(confs)/len(confs)*100,1)}%" if confs else "N/A")

        st.markdown("---")

        # ── Filtros y tabla comparativa ──
        st.header("🔍 Comparación por Artículo")
        c1, c2, c3 = st.columns(3)
        with c1:
            filter_models = st.selectbox("Cantidad de modelos:",
                                         ["Todos", "4 modelos", "3 modelos", "2 modelos"])
        with c2:
            filter_agreement = st.selectbox("Concordancia:",
                                            ["Todos", "Todos coinciden", "Hay diferencias"])
        with c3:
            filter_type = st.selectbox("Tipo:", ["Todos"] + list(type_labels.values()))

        df_f = df.copy()
        if filter_models != "Todos":
            df_f = df_f[df_f['models_count'] == int(filter_models.split()[0])]
        if filter_agreement == "Todos coinciden":
            df_f = df_f[
                (df_f['perplexity_type'] == df_f['xiaomi_type']) &
                (df_f['perplexity_type'] == df_f['nvidia_type']) &
                (df_f['perplexity_type'] == df_f['mistral_type'])
            ]
        elif filter_agreement == "Hay diferencias":
            df_f = df_f[~(
                (df_f['perplexity_type'] == df_f['xiaomi_type']) &
                (df_f['perplexity_type'] == df_f['nvidia_type']) &
                (df_f['perplexity_type'] == df_f['mistral_type'])
            )]
        if filter_type != "Todos":
            tk = [k for k, v in type_labels.items() if v == filter_type][0]
            df_f = df_f[
                (df_f['perplexity_type'] == tk) | (df_f['xiaomi_type'] == tk) |
                (df_f['nvidia_type'] == tk)     | (df_f['mistral_type'] == tk)
            ]

        MAX_EXPANDERS = 30
        st.subheader(f"📄 {len(df_f)} artículos encontrados"
                     + (f" (mostrando los primeros {MAX_EXPANDERS})" if len(df_f) > MAX_EXPANDERS else ""))

        for _, row in df_f.head(MAX_EXPANDERS).iterrows():
            with st.expander(f"📰 {str(row['title'])[:100]}… ({row['newspaper']})"):
                c1, c2 = st.columns([3, 1])
                with c1:
                    st.markdown(f"**Título:** {row['title']}")
                    st.markdown(f"**Periódico:** {row['newspaper']}  |  **Palabras:** {row['word_count']}")
                with c2:
                    st.markdown(f"**Modelos:** {row['models_count']}/4")
                    types = [t for t in [row['perplexity_type'], row['xiaomi_type'],
                                         row['nvidia_type'], row['mistral_type']] if t]
                    if len(set(types)) == 1:
                        st.success("✅ Coinciden")
                    else:
                        st.warning("⚠️ Difieren")
                    if row['manual_label']:
                        st.info(f"📝 {type_labels.get(row['manual_label'], row['manual_label'])}")

                rows = []
                for modelo, col_t, col_c, col_j in [
                    ('🔵 Perplexity', 'perplexity_type', 'perplexity_confidence', 'perplexity_justification'),
                    ('🟡 Xiaomi',     'xiaomi_type',     'xiaomi_confidence',     'xiaomi_justification'),
                    ('🟢 Nvidia',     'nvidia_type',     'nvidia_confidence',     'nvidia_justification'),
                    ('🔴 Mistral',    'mistral_type',    'mistral_confidence',    'mistral_justification'),
                ]:
                    if row[col_t]:
                        rows.append({
                            'Modelo': modelo,
                            'Tipo': type_labels.get(row[col_t], row[col_t]),
                            'Confianza': f"{row[col_c]*100:.0f}%" if row[col_c] else 'N/A',
                            'Justificación': (str(row[col_j])[:100] + '…') if row[col_j] else 'N/A',
                        })
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

        st.markdown("---")

        # ── Concordancia ──
        st.header("📊 Análisis de Concordancia")
        df4 = df[df['models_count'] == 4].copy()
        if len(df4) > 0:
            c1, c2 = st.columns(2)
            with c1:
                conc_rows = []
                for tk, tl in type_labels.items():
                    sub = df4[(df4['perplexity_type'] == tk) | (df4['xiaomi_type'] == tk) |
                               (df4['nvidia_type'] == tk)    | (df4['mistral_type'] == tk)]
                    if len(sub):
                        conc = sub[(sub['perplexity_type'] == tk) & (sub['xiaomi_type'] == tk) &
                                   (sub['nvidia_type'] == tk)     & (sub['mistral_type'] == tk)]
                        conc_rows.append({'Tipo': tl, 'Total': len(sub),
                                          'Concordantes': len(conc),
                                          'Porcentaje': round(len(conc)/len(sub)*100, 1)})
                if conc_rows:
                    fig = px.bar(pd.DataFrame(conc_rows), x='Tipo', y='Porcentaje',
                                 title='Concordancia por Tipo (%)',
                                 color='Porcentaje', color_continuous_scale='greens')
                    st.plotly_chart(fig, use_container_width=True)

            with c2:
                st.subheader("Perplexity vs otros")
                for mn, cn in [('Xiaomi', 'xiaomi_type'), ('Nvidia', 'nvidia_type'),
                                ('Mistral', 'mistral_type')]:
                    m = int((df4['perplexity_type'] == df4[cn]).sum())
                    st.metric(f"vs {mn}", f"{round(m/len(df4)*100,1)}%", f"{m}/{len(df4)}")
        else:
            st.info("No hay artículos con 4 modelos aún")

        st.markdown("---")

        # ── Exportar ──
        st.header("📥 Exportar")
        _, c2, _ = st.columns(3)
        with c2:
            exp = df_f[['id', 'newspaper', 'title', 'date_published', 'word_count',
                         'perplexity_type', 'perplexity_confidence',
                         'xiaomi_type', 'xiaomi_confidence',
                         'nvidia_type', 'nvidia_confidence',
                         'mistral_type', 'mistral_confidence',
                         'manual_label', 'models_count']].copy()
            exp.columns = ['ID', 'Periódico', 'Título', 'Fecha', 'Palabras',
                           'Perplexity', 'Conf. Perplexity',
                           'Xiaomi', 'Conf. Xiaomi',
                           'Nvidia', 'Conf. Nvidia',
                           'Mistral', 'Conf. Mistral',
                           'Etiqueta Manual', 'N Modelos']
            csv_bytes = ('\ufeff' + exp.to_csv(index=False)).encode('utf-8')
            st.download_button("📥 Descargar CSV", csv_bytes,
                               f'comparacion_{pd.Timestamp.now().strftime("%Y%m%d")}.csv',
                               mime='text/csv', use_container_width=True)

        st.caption("💡 Perplexity (pago) · Xiaomi, Nvidia, Mistral (gratis vía OpenRouter)")

# ══════════════════════════════════════════════
# TAB 2 – Modelos vs Etiqueta Manual
# ══════════════════════════════════════════════
with tab2:
    st.header("🆚 Modelos Automáticos vs Etiqueta Manual")
    st.markdown(
        "Compara las predicciones de cada modelo con la **etiqueta manual**. "
        "Las etiquetas son preliminares (generadas por keywords) — "
        "puedes corregirlas en **Página 14 · Validar Exploitation**."
    )

    with st.spinner("Cargando datos de etiquetado manual..."):
        df_m = load_manual_comparison_data()

    if df_m.empty:
        st.warning("⚠️ No hay artículos con etiqueta manual asignada aún")
    else:
        # ── Métricas rápidas ──
        dist = df_m['manual_label'].value_counts()
        c1, c2, c3, c4, c5 = st.columns(5)
        with c1: st.metric("Total etiquetados", len(df_m))
        with c2: st.metric("💰 Fraude Inversión",  int(dist.get('investment_fraud', 0)))
        with c3: st.metric("🏦 Préstamos Online",  int(dist.get('online_loan', 0)))
        with c4: st.metric("🎰 Apuestas Online",   int(dist.get('gambling', 0)))
        with c5: st.metric("⚪ Ninguno",            int(dist.get('none', 0)))

        st.markdown("---")

        # ── Sección 1: Distribuciones ──
        st.subheader("📊 Distribuciones: Manual vs Modelos")

        with st.spinner("Calculando distribuciones..."):
            dist_rows = []
            for lbl in label_order:
                dist_rows.append({'Fuente': 'Manual',
                                  'Etiqueta': label_display[lbl],
                                  'Cantidad': int((df_m['manual_label'] == lbl).sum())})
            for mn, (tc, ac) in model_cols.items():
                sub = df_m[df_m[ac]]
                if len(sub):
                    for lbl in label_order:
                        dist_rows.append({'Fuente': mn,
                                          'Etiqueta': label_display[lbl],
                                          'Cantidad': int((sub[tc] == lbl).sum())})
            dist_df = pd.DataFrame(dist_rows)

        c1, c2 = st.columns(2)
        with c1:
            fig = px.bar(dist_df, x='Fuente', y='Cantidad', color='Etiqueta',
                         barmode='stack', title='Distribución absoluta',
                         color_discrete_map=label_colors)
            st.plotly_chart(fig, use_container_width=True)

        with c2:
            pct_rows = []
            for src in dist_df['Fuente'].unique():
                sub = dist_df[dist_df['Fuente'] == src]
                total = sub['Cantidad'].sum()
                if total > 0:
                    for _, r in sub.iterrows():
                        pct_rows.append({'Fuente': r['Fuente'], 'Etiqueta': r['Etiqueta'],
                                         'Porcentaje': round(r['Cantidad'] / total * 100, 1)})
            fig2 = px.bar(pd.DataFrame(pct_rows), x='Fuente', y='Porcentaje', color='Etiqueta',
                          barmode='stack', title='Distribución porcentual (%)',
                          color_discrete_map=label_colors)
            fig2.update_layout(yaxis_range=[0, 100])
            st.plotly_chart(fig2, use_container_width=True)

        st.markdown("---")

        # ── Sección 2: Accuracy por modelo ──
        st.subheader("🎯 Accuracy por Modelo vs Etiqueta Manual")

        with st.spinner("Calculando accuracy..."):
            df_json = df_m.to_json(orient='split', date_format='iso')
            acc_df, heat_df = compute_accuracy_data(df_json)

        if not acc_df.empty:
            c1, c2 = st.columns(2)
            with c1:
                fig_acc = px.bar(acc_df, x='Modelo', y='Accuracy (%)',
                                 title='Accuracy vs Etiqueta Manual',
                                 color='Accuracy (%)', color_continuous_scale='blues',
                                 text='Accuracy (%)')
                fig_acc.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
                fig_acc.update_layout(yaxis_range=[0, 110])
                st.plotly_chart(fig_acc, use_container_width=True)
            with c2:
                st.dataframe(acc_df.style.format({'Accuracy (%)': '{:.1f}%'}),
                             use_container_width=True, hide_index=True)

        st.markdown("---")

        # ── Sección 3: Heatmap accuracy por etiqueta ──
        st.subheader("🗺️ Accuracy por Etiqueta y Modelo")

        if not heat_df.empty:
            pivot = heat_df.pivot(index='Etiqueta', columns='Modelo', values='Accuracy')

            # Construir texto seguro para el heatmap
            text_matrix = []
            for row_vals in pivot.values:
                text_row = []
                for v in row_vals:
                    if v is None or (isinstance(v, float) and pd.isna(v)):
                        text_row.append("N/D")
                    else:
                        text_row.append(f"{v:.0f}%")
                text_matrix.append(text_row)

            fig_h = go.Figure(go.Heatmap(
                z=pivot.values.tolist(),
                x=pivot.columns.tolist(),
                y=pivot.index.tolist(),
                colorscale='RdYlGn', zmin=0, zmax=100,
                text=text_matrix, texttemplate="%{text}",
                textfont={"size": 14}, hoverongaps=False
            ))
            fig_h.update_layout(title='Accuracy por Etiqueta y Modelo (%)',
                                 xaxis_title='Modelo', yaxis_title='Etiqueta Manual',
                                 height=350)
            st.plotly_chart(fig_h, use_container_width=True)

        st.markdown("---")

        # ── Sección 4: Matriz de confusión interactiva ──
        st.subheader("❌ Matriz de Confusión por Modelo")

        model_sel = st.selectbox("Selecciona modelo:", list(model_cols.keys()), key="model_conf")
        tc_sel, ac_sel = model_cols[model_sel]
        df_cmp = df_m[df_m[ac_sel] & df_m[tc_sel].notna()].copy()

        if len(df_cmp) > 0:
            c1, c2 = st.columns(2)
            with c1:
                # Construir confusion matrix directamente con pivot
                df_cmp['pred_lbl'] = df_cmp[tc_sel].map(lambda x: label_display.get(x, x))
                df_cmp['true_lbl'] = df_cmp['manual_label'].map(lambda x: label_display.get(x, x))
                conf_raw = pd.crosstab(df_cmp['true_lbl'], df_cmp['pred_lbl'])
                all_lbls = [label_display[l] for l in label_order if label_display[l] in
                            set(conf_raw.index.tolist() + conf_raw.columns.tolist())]
                conf_raw = conf_raw.reindex(index=all_lbls, columns=all_lbls, fill_value=0)

                fig_c = go.Figure(go.Heatmap(
                    z=conf_raw.values.tolist(),
                    x=conf_raw.columns.tolist(),
                    y=conf_raw.index.tolist(),
                    colorscale='Blues',
                    text=conf_raw.values.tolist(),
                    texttemplate="%{text}",
                    textfont={"size": 13}
                ))
                fig_c.update_layout(
                    title=f'Confusión: {model_sel} vs Manual',
                    xaxis_title=f'Predicción {model_sel}',
                    yaxis_title='Etiqueta Manual', height=350
                )
                st.plotly_chart(fig_c, use_container_width=True)

            with c2:
                df_wrong = df_cmp[df_cmp['manual_label'] != df_cmp[tc_sel]]
                st.markdown(f"**{len(df_wrong)} artículos donde {model_sel} difiere del manual**")
                if not df_wrong.empty:
                    wd = df_wrong[['title', 'newspaper', 'manual_label', tc_sel]].copy()
                    wd.columns = ['Título', 'Periódico', 'Manual', model_sel]
                    wd['Manual']     = wd['Manual'].map(lambda x: type_labels.get(x, x))
                    wd[model_sel]    = wd[model_sel].map(lambda x: type_labels.get(x, x) if x else '—')
                    wd['Título']     = wd['Título'].str[:60] + '…'
                    st.dataframe(wd, use_container_width=True, hide_index=True, height=310)
        else:
            st.info(f"No hay artículos analizados por {model_sel} aún")

        st.markdown("---")

        # ── Sección 5: Por periódico ──
        st.subheader("📰 Distribución Manual por Periódico")
        newspapers = sorted(df_m['newspaper'].dropna().unique().tolist())
        np_sel = st.multiselect("Periódicos:", newspapers,
                                default=newspapers[:6] if len(newspapers) > 6 else newspapers)
        if np_sel:
            np_rows = []
            for np_name in np_sel:
                sub = df_m[df_m['newspaper'] == np_name]
                for lbl in label_order:
                    np_rows.append({'Periódico': np_name,
                                    'Etiqueta': label_display[lbl],
                                    'Cantidad': int((sub['manual_label'] == lbl).sum())})
            fig_np = px.bar(pd.DataFrame(np_rows), x='Periódico', y='Cantidad',
                            color='Etiqueta', barmode='stack',
                            title='Distribución Manual por Periódico',
                            color_discrete_map=label_colors)
            st.plotly_chart(fig_np, use_container_width=True)

        st.markdown("---")

        # ── Sección 6: Tabla exploratoria ──
        st.subheader("🔎 Explorar Artículos")
        c1, c2 = st.columns(2)
        with c1:
            filt_lbl = st.selectbox("Etiqueta manual:",
                                    ["Todas"] + [label_display[l] for l in label_order])
        with c2:
            filt_agr = st.selectbox("Concordancia con Perplexity:",
                                    ["Todos", "Coinciden", "Difieren"])

        df_exp = df_m[df_m['perplexity_analyzed']].copy()
        if filt_lbl != "Todas":
            lk = [k for k, v in label_display.items() if v == filt_lbl]
            if lk:
                df_exp = df_exp[df_exp['manual_label'] == lk[0]]
        if filt_agr == "Coinciden":
            df_exp = df_exp[df_exp['manual_label'] == df_exp['perplexity_type']]
        elif filt_agr == "Difieren":
            df_exp = df_exp[df_exp['manual_label'] != df_exp['perplexity_type']]

        show = df_exp[['id', 'title', 'newspaper', 'manual_label',
                        'perplexity_type', 'xiaomi_type', 'nvidia_type', 'mistral_type']].copy()
        show.columns = ['ID', 'Título', 'Periódico', 'Manual',
                         'Perplexity', 'Xiaomi', 'Nvidia', 'Mistral']
        for col in ['Manual', 'Perplexity', 'Xiaomi', 'Nvidia', 'Mistral']:
            show[col] = show[col].map(lambda x: type_labels.get(x, x) if x else '—')
        show['Título'] = show['Título'].str[:70] + '…'

        st.dataframe(show, use_container_width=True, hide_index=True, height=400)
        st.caption(
            f"📝 {len(df_exp)} artículos · "
            "Corrige etiquetas en **Página 14 · Validar Exploitation**"
        )
