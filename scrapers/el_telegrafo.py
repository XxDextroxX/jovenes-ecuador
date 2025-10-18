"""
Scraper para El Telégrafo (eltelegrafo.com.ec)
"""

import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime


class ElTelegrafoScraper:
    """Scraper específico para El Telégrafo"""

    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        }

    def scrape(self, url: str) -> dict:
        """
        Extrae contenido de una noticia de El Telégrafo

        Args:
            url: URL de la noticia

        Returns:
            Dict con título, autor, fecha y contenido
        """
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'lxml')

            # EXTRAER TÍTULO
            title_elem = soup.select_one('h1')
            title = title_elem.get_text().strip() if title_elem else "Título no encontrado"

            # EXTRAER AUTOR
            author_elem = soup.select_one('span.byline, div.author, .author-name')
            author = author_elem.get_text().strip() if author_elem else "Autor no disponible"

            # EXTRAER FECHA
            date_elem = soup.select_one('time')
            date_published = None
            if date_elem:
                date_published = date_elem.get('datetime') or date_elem.get_text().strip()
            else:
                # Buscar fecha en el texto
                body_text = soup.get_text()
                date_match = re.search(r'\b(\d{1,2} de [a-z]+ de \d{4})\b', body_text, re.IGNORECASE)
                date_published = date_match.group(0) if date_match else "Fecha no disponible"

            # EXTRAER CONTENIDO COMPLETO
            content_div = soup.select_one('div.k2_items_article, div.article-body, article, .content-body')
            full_content = []

            if content_div:
                # Primer párrafo (introducción)
                intro_p = content_div.find('p')
                if intro_p:
                    intro_text = intro_p.get_text().strip()
                    if intro_text and len(intro_text) > 20:
                        full_content.append(intro_text)

                # Subtítulos y párrafos
                elements = content_div.find_all(['h2', 'h3', 'p'])
                for elem in elements:
                    text = elem.get_text().strip()
                    if not text or len(text) < 20:
                        continue

                    # Filtrar contenido no deseado
                    if any(keyword in text.lower() for keyword in [
                        'te puede interesar', 'pic.twitter.com', 'léaloenet',
                        'suscríbete', 'compartir', 'twitter', 'facebook'
                    ]):
                        continue

                    if elem.name in ['h2', 'h3']:
                        full_content.append(f"### {text}")
                    elif elem.name == 'p':
                        full_content.append(text)

            # Unir contenido
            full_text = '\n\n'.join(full_content).strip()
            full_text = re.sub(r'\s+', ' ', full_text)  # Limpiar espacios

            return {
                'success': True,
                'title': title,
                'author': author,
                'date_published': date_published,
                'content': full_text,
                'word_count': len(full_text.split()),
                'error': None
            }

        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f"Error de conexión: {str(e)}",
                'title': None,
                'author': None,
                'date_published': None,
                'content': None,
                'word_count': 0
            }
        except Exception as e:
            return {
                'success': False,
                'error': f"Error al procesar: {str(e)}",
                'title': None,
                'author': None,
                'date_published': None,
                'content': None,
                'word_count': 0
            }
