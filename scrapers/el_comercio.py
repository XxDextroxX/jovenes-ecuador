"""
Scraper para El Comercio (elcomercio.com)
"""

import requests
from bs4 import BeautifulSoup
import re
from datetime import datetime


class ElComercioScraper:
    """Scraper específico para El Comercio"""

    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'es-ES,es;q=0.5',
        }

    def scrape(self, url: str) -> dict:
        """
        Extrae contenido de una noticia de El Comercio

        Args:
            url: URL de la noticia

        Returns:
            Dict con título, autor, fecha y contenido
        """
        try:
            # Hacer la petición
            response = requests.get(url, headers=self.headers, timeout=10, verify=False)
            response.raise_for_status()

            # Parsear HTML con lxml
            soup = BeautifulSoup(response.content, 'lxml')

            # EXTRAER TÍTULO
            title_selectors = ['h1.article-title', 'h1']
            title = ""
            for selector in title_selectors:
                title_elem = soup.select_one(selector)
                if title_elem:
                    title = title_elem.get_text().strip()
                    break
            if not title:
                title = "Título no encontrado"

            # EXTRAER AUTOR (byline específico)
            author_selectors = ['span.byline__name', 'div.author-name', '.byline a']
            author = ""
            for selector in author_selectors:
                author_elem = soup.select_one(selector)
                if author_elem:
                    author = author_elem.get_text().strip()
                    break
            if not author:
                author = "Autor no disponible"

            # EXTRAER FECHA
            date_selectors = ['time', 'meta[property="article:published_time"]', '.publish-date']
            date_published = ""
            for selector in date_selectors:
                date_elem = soup.select_one(selector)
                if date_elem:
                    date_published = date_elem.get('datetime') or date_elem.get_text().strip()
                    break
            if not date_published:
                # Inferir de texto
                body_text = soup.get_text()
                date_match = re.search(r'\b(\d{1,2} de [a-z]+ de \d{4})\b', body_text, re.IGNORECASE)
                date_published = date_match.group(0) if date_match else "Fecha no disponible"

            # EXTRAER CONTENIDO COMPLETO
            content_selectors = ['div.article-body', 'article .content', '.story-body']
            full_content = []
            content_found = False

            for selector in content_selectors:
                content_div = soup.select_one(selector)
                if content_div:
                    # Buscar subtítulos y párrafos
                    elements = content_div.find_all(['h2', 'h3', 'p'])
                    current_subtitle = ""
                    for elem in elements:
                        text = elem.get_text().strip()
                        if not text or len(text) < 20:
                            continue
                        # Filtrar ruido (anuncios, "Más noticias", fotos, etc.)
                        if any(keyword in text.lower() for keyword in ['más noticias', 'foto:', 'publicidad', 'relacionado']):
                            continue
                        if elem.name in ['h2', 'h3']:
                            current_subtitle = text
                            full_content.append(f"### {current_subtitle}")
                        elif elem.name == 'p':
                            # Incluir subtítulo o lead inicial
                            full_content.append(text)

                    content_found = True
                    break

            # Fallback si no se encuentra: buscar todos los p en el body
            if not content_found:
                paragraphs = soup.find_all('p')
                full_content = [p.get_text().strip() for p in paragraphs if len(p.get_text().strip()) > 30 and 'elcomercio.com' not in p.get_text().lower()]

            # Unir en texto completo con breaks
            full_text = '\n\n'.join(full_content).strip()
            full_text = re.sub(r'\s+', ' ', full_text)  # Limpiar espacios extra
            full_text = full_text.replace('## ', '')  # Limpiar subtítulos markdown si hay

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
