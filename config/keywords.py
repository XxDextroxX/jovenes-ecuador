"""
Keywords para búsqueda de noticias sobre problemáticas financieras juveniles
"""

# Problemáticas financieras
KEYWORDS_FINANCIAL = [
    'criptomoneda',
    'bitcoin',
    'préstamo informal',
    'gota a gota',
    'estafa piramidal',
    'pirámide financiera',
    'apuesta online',
    'casino online',
    'juego de azar',
    'deuda',
    'usura',
    'fraude financiero',
    'inversión fraudulenta',
    'esquema ponzi'
]

# Grupos demográficos
KEYWORDS_DEMOGRAPHIC = [
    'jóvenes',
    'adolescentes',
    'juventud',
    'estudiantes',
    'millennials',
    'generación z',
    'gen z',
    'universitarios'
]

# Contexto del problema para el prompt
SEARCH_CONTEXT = """
Busca artículos periodísticos sobre problemáticas socioeconómicas que afectan a jóvenes ecuatorianos, específicamente:
- Estafas piramidales y esquemas Ponzi
- Préstamos informales (gota a gota, usura)
- Criptomonedas y fraudes financieros
- Juegos de apuestas online y adicciones financieras
- Deudas y crisis económicas juveniles

Enfoque: cómo los medios presentan estas problemáticas (victimización vs responsabilidad individual).
"""
