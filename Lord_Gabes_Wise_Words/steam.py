import requests
from html.parser import HTMLParser

class TextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def clean_html(value):
    parser = TextParser()
    parser.feed(value or '')
    return ' '.join(' '.join(parser.parts).split())


def search_games(name):
    response = requests.get('https://store.steampowered.com/api/storesearch/',
                            params={'term': name, 'cc': 'PH', 'l': 'english'}, timeout=12)
    response.raise_for_status()
    return response.json().get('items', [])[:5]


def game_details(appid):
    response = requests.get('https://store.steampowered.com/api/appdetails',
                            params={'appids': appid, 'cc': 'PH', 'l': 'english'}, timeout=12)
    response.raise_for_status()
    item = response.json().get(str(appid), {})
    if not item.get('success'):
        return None
    data = item['data']
    requirements = data.get('pc_requirements')
    if not isinstance(requirements, dict):
        requirements = {}
    price = data.get('price_overview') or {}
    return {'name': data['name'], 'appid': appid,
            'price': 'Free to play' if data.get('is_free') else price.get('final_formatted', 'Unavailable'),
            'genres': ', '.join(g['description'] for g in data.get('genres', [])),
            'minimum': clean_html(requirements.get('minimum')) or 'Not listed',
            'recommended': clean_html(requirements.get('recommended')) or 'Not listed',
            'header_image': data.get('header_image', ''),
            'description': clean_html(data.get('short_description'))[:500],
            'url': f'https://store.steampowered.com/app/{appid}/'}
