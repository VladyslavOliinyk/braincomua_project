"""
Parse product data from brain.com.ua using Requests and BeautifulSoup4.
Direct URL access to iPhone 16 Pro Max product page.
Data is saved to Django PostgreSQL database.
"""

from load_django import *
from parser_app.models import Product

import json
import re
import requests
from bs4 import BeautifulSoup
from pprint import pprint


headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Accept-Language': 'uk-UA,uk;q=0.9,en-US;q=0.8,en;q=0.7',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
    'Referer': 'https://www.google.com/',
    'Connection': 'keep-alive',
    'Cache-Control': 'no-cache',
    'Pragma': 'no-cache',
    'Upgrade-Insecure-Requests': '1',
    'DNT': '1',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'same-origin',
    'Sec-Fetch-User': '?1',
}

url = 'https://brain.com.ua/ukr/Mobilniy_telefon_Apple_iPhone_16_Pro_Max_256GB_Black_Titanium-p1145443.html'

r = requests.get(url, headers=headers)
soup = BeautifulSoup(r.text, 'lxml')

product = {}

# --- Parse JSON-LD for reliable structured data ---
jsonld_data = None
for script in soup.find_all('script', attrs={'type': 'application/ld+json'}):
    try:
        data = json.loads(script.string)
        if data.get('@type') == 'Product':
            jsonld_data = data
            break
    except (json.JSONDecodeError, TypeError):
        pass

# Title
try:
    product['title'] = soup.find('h1', attrs={'class': 'main-title'}).text.strip()
except AttributeError:
    product['title'] = None

# Manufacturer (from JSON-LD)
try:
    product['manufacturer'] = jsonld_data['brand']['name']
except (TypeError, KeyError):
    product['manufacturer'] = None

# Price
try:
    price_wrapper = soup.find('div', attrs={'class': 'br-pr-price main-price-block'})
    price_span = price_wrapper.find('div', attrs={'class': 'price-wrapper'}).find('span')
    product['price'] = price_span.text.strip().replace(' ', '')
except AttributeError:
    product['price'] = None

# Sale price (old price before discount)
try:
    old_price_el = soup.find('div', attrs={'class': 'br-pr-old-price'})
    product['sale_price'] = old_price_el.text.strip().replace(' ', '').replace('₴', '').strip()
except AttributeError:
    product['sale_price'] = None

# Product code
try:
    product['product_code'] = soup.find('span', attrs={'class': 'br-pr-code-val'}).text.strip()
except AttributeError:
    product['product_code'] = None

# Photos (all images with class br-main-img)
try:
    photo_tags = soup.find_all('img', attrs={'class': 'br-main-img'})
    product['photos'] = [img.get('src') for img in photo_tags if img.get('src')]
except AttributeError:
    product['photos'] = []

# Review count
try:
    review_el = soup.find('li', attrs={'class': 'scroll-to-reviews'})
    review_text = review_el.text.strip()
    match = re.search(r'\((\d+)\)', review_text)
    product['review_count'] = int(match.group(1)) if match else None
except AttributeError:
    product['review_count'] = None

# --- Parse characteristics from HTML ---
specifications = {}
chr_container = soup.find('div', attrs={'id': 'br-characteristics'})

if chr_container:
    chr_items = chr_container.find_all('div', attrs={'class': 'br-pr-chr-item'})
    for item in chr_items:
        rows = item.find('div')
        if rows:
            for row in rows.find_all('div', recursive=False):
                spans = row.find_all('span')
                if len(spans) >= 2:
                    label = spans[0].text.strip()
                    value = spans[1].text.strip()
                    # Clean up extra whitespace from multi-value fields
                    value = re.sub(r'\s{2,}', ' ', value)
                    specifications[label] = value

product['specifications'] = specifications

# Extract specific fields from specifications
product['color'] = specifications.get('Колір', None)
product['memory'] = specifications.get("Вбудована пам'ять", None)
product['screen_diagonal'] = specifications.get('Діагональ екрану', None)
product['screen_resolution'] = specifications.get('Роздільна здатність екрану', None)

# --- Print results ---
print('=' * 60)
print('RESULTS (Requests + BS4):')
print('=' * 60)
pprint(product)

# --- Save to database ---
obj, created = Product.objects.get_or_create(
    product_code=product['product_code'],
    source='requests_bs4',
    title=product['title'],
    color=product['color'],
    memory=product['memory'],
    manufacturer=product['manufacturer'],
    price=product['price'],
    sale_price=product['sale_price'],
    photos=product['photos'],
    review_count=product['review_count'],
    screen_diagonal=product['screen_diagonal'],
    screen_resolution=product['screen_resolution'],
    specifications=product['specifications'],
)

if created:
    print('\nProduct saved to database successfully.')
else:
    print('\nProduct already exists in database.')
