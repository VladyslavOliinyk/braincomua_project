"""
Parse product data from brain.com.ua using Playwright.
Searches for 'Apple iPhone 15 128GB Black', clicks the first result,
and extracts product information from the product page.
Data is saved to Django PostgreSQL database.
"""

import os
os.environ['DJANGO_ALLOW_ASYNC_UNSAFE'] = 'true'

from load_django import *
from parser_app.models import Product

import re
from pprint import pprint
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout


SEARCH_QUERY = 'Apple iPhone 15 128GB Black'


def parse_product(page):
    """Extract product data from a product page."""
    product = {}

    # Title
    try:
        product['title'] = page.locator(
            'xpath=//h1[contains(@class, "main-title")]'
        ).text_content().strip()
    except PlaywrightTimeout:
        product['title'] = None

    # Manufacturer
    try:
        product['manufacturer'] = page.locator(
            'xpath=//div[@id="br-characteristics"]//span[text()="Виробник"]/following-sibling::span'
        ).text_content().strip()
    except PlaywrightTimeout:
        product['manufacturer'] = None

    # Price
    try:
        price_text = page.locator(
            'xpath=//div[contains(@class, "br-pr-price") and contains(@class, "main-price-block")]//div[contains(@class, "price-wrapper")]/span'
        ).first.text_content().strip()
        product['price'] = price_text.replace(' ', '')
    except PlaywrightTimeout:
        product['price'] = None

    # Sale price (old price before discount)
    try:
        old_price_text = page.locator(
            'xpath=//div[contains(@class, "br-pr-old-price")]//span'
        ).first.text_content().strip()
        product['sale_price'] = old_price_text.replace(' ', '').replace('₴', '').strip()
    except PlaywrightTimeout:
        product['sale_price'] = None

    # Product code
    try:
        product['product_code'] = page.locator(
            'xpath=//span[contains(@class, "br-pr-code-val")]'
        ).first.text_content().strip()
    except PlaywrightTimeout:
        product['product_code'] = None

    # Photos
    try:
        photo_elements = page.locator('xpath=//img[contains(@class, "br-main-img")]').all()
        product['photos'] = [img.get_attribute('src') for img in photo_elements if img.get_attribute('src')]
    except PlaywrightTimeout:
        product['photos'] = []

    # Review count
    try:
        review_text = page.locator(
            'xpath=//li[contains(@class, "scroll-to-reviews")]'
        ).first.text_content().strip()
        match = re.search(r'\((\d+)\)', review_text)
        product['review_count'] = int(match.group(1)) if match else None
    except PlaywrightTimeout:
        product['review_count'] = None

    # Screen diagonal
    try:
        product['screen_diagonal'] = page.locator(
            'xpath=//div[@id="br-characteristics"]//span[text()="Діагональ екрану"]/following-sibling::span'
        ).text_content().strip()
    except PlaywrightTimeout:
        product['screen_diagonal'] = None

    # Screen resolution
    try:
        product['screen_resolution'] = page.locator(
            'xpath=//div[@id="br-characteristics"]//span[text()="Роздільна здатність екрану"]/following-sibling::span'
        ).text_content().strip()
    except PlaywrightTimeout:
        product['screen_resolution'] = None

    # Color
    try:
        product['color'] = page.locator(
            'xpath=//div[@id="br-characteristics"]//span[text()="Колір"]/following-sibling::span'
        ).text_content().strip()
    except PlaywrightTimeout:
        product['color'] = None

    # Memory
    try:
        product['memory'] = page.locator(
            'xpath=//div[@id="br-characteristics"]//span[contains(text(), "Вбудована пам")]/following-sibling::span'
        ).text_content().strip()
    except PlaywrightTimeout:
        product['memory'] = None

    # All specifications as dictionary
    specifications = {}
    try:
        chr_container = page.locator('xpath=//div[@id="br-characteristics"]')
        rows = chr_container.locator('xpath=.//div[contains(@class, "br-pr-chr-item")]/div/div').all()
        for row in rows:
            spans = row.locator('xpath=./span').all()
            if len(spans) >= 2:
                label = spans[0].text_content().strip()
                value = re.sub(r'\s{2,}', ' ', spans[1].text_content().strip())
                specifications[label] = value
    except PlaywrightTimeout:
        pass
    product['specifications'] = specifications

    return product


with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()

    try:
        # Step 1 — Open brain.com.ua
        page.goto('https://brain.com.ua/ukr/')
        page.wait_for_load_state('networkidle')

        # Step 2 — Enter search query
        search_input = page.locator(
            'xpath=(//input[contains(@class, "quick-search-input")])[2]'
        )
        search_input.click()
        search_input.fill(SEARCH_QUERY)

        # Step 3 — Click search (press Enter)
        search_input.press('Enter')
        page.wait_for_load_state('networkidle')

        # Step 4 — Click the first search result
        first_result = page.locator(
            'xpath=//div[contains(@class, "br-pp") and contains(@class, "br-pp-ex")]//a[contains(@href, "-p")]'
        ).first
        first_result.click(timeout=10000)
        page.wait_for_load_state('networkidle')

        # Step 5 — Parse product data
        product = parse_product(page)

        # Step 6 — Print results
        print('=' * 60)
        print('RESULTS (Playwright):')
        print('=' * 60)
        pprint(product)

        # Save to database
        obj, created = Product.objects.get_or_create(
            product_code=product['product_code'],
            source='playwright',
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

    except PlaywrightTimeout:
        print('Error: timed out waiting for element. Search may have returned no results.')

    finally:
        browser.close()
