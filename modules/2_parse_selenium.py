"""
Parse product data from brain.com.ua using Selenium.
Searches for 'Apple iPhone 15 128GB Black', clicks the first result,
and extracts product information from the product page.
Data is saved to Django PostgreSQL database.
"""

from load_django import *
from parser_app.models import Product

import re
import time
from pprint import pprint

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    NoSuchElementException,
    TimeoutException,
)
from webdriver_manager.chrome import ChromeDriverManager


SEARCH_QUERY = 'Apple iPhone 15 128GB Black'

options = webdriver.ChromeOptions()
options.add_argument('--disable-blink-features=AutomationControlled')
options.add_argument('--lang=uk-UA')
options.add_argument('--window-size=1920,1080')

service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=options)
wait = WebDriverWait(driver, 15)

try:
    # Step 1 — Open brain.com.ua
    driver.get('https://brain.com.ua/ukr/')
    time.sleep(2)

    # Step 2 — Enter the search query
    search_input = wait.until(
        EC.element_to_be_clickable((By.XPATH, '(//input[contains(@class, "quick-search-input")])[2]'))
    )
    search_input.click()
    search_input.clear()
    search_input.send_keys(SEARCH_QUERY)

    # Step 3 — Click the search button (press Enter)
    search_input.send_keys(Keys.ENTER)
    time.sleep(3)

    # Step 4 — Click the first search result
    first_result = wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, '//div[contains(@class, "br-pp") and contains(@class, "br-pp-ex")]//a[contains(@href, "-p")]')
        )
    )
    first_result.click()
    time.sleep(3)

    # Click "Характеристики" tab to load all specs
    try:
        chars_tab = driver.find_element(By.XPATH, '//a[text()="Характеристики"]')
        driver.execute_script("arguments[0].click();", chars_tab)
        time.sleep(2)
    except NoSuchElementException:
        pass

    # Scroll down to load characteristics
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")
    time.sleep(2)

    # Step 5 — Parse product data
    product = {}

    # Title
    try:
        product['title'] = driver.find_element(
            By.XPATH, '//h1[contains(@class, "main-title")]'
        ).get_attribute('textContent').strip()
    except NoSuchElementException:
        product['title'] = None

    # Manufacturer (from characteristics)
    try:
        product['manufacturer'] = driver.find_element(
            By.XPATH, '//div[@id="br-characteristics"]//span[text()="Виробник"]/following-sibling::span'
        ).get_attribute('textContent').strip()
    except NoSuchElementException:
        product['manufacturer'] = None

    # Price
    try:
        price_el = driver.find_element(
            By.XPATH, '//div[contains(@class, "br-pr-price") and contains(@class, "main-price-block")]//div[contains(@class, "price-wrapper")]/span'
        )
        product['price'] = price_el.get_attribute('textContent').strip().replace(' ', '')
    except NoSuchElementException:
        product['price'] = None

    # Sale price (old price before discount)
    try:
        old_price_el = driver.find_element(
            By.XPATH, '//div[contains(@class, "br-pr-old-price")]//span'
        )
        product['sale_price'] = old_price_el.get_attribute('textContent').strip().replace(' ', '').replace('₴', '').strip()
    except NoSuchElementException:
        product['sale_price'] = None

    # Product code
    try:
        product['product_code'] = driver.find_element(
            By.XPATH, '//span[contains(@class, "br-pr-code-val")]'
        ).get_attribute('textContent').strip()
    except NoSuchElementException:
        product['product_code'] = None

    # Photos
    try:
        photo_elements = driver.find_elements(By.XPATH, '//img[contains(@class, "br-main-img")]')
        product['photos'] = [img.get_attribute('src') for img in photo_elements if img.get_attribute('src')]
    except NoSuchElementException:
        product['photos'] = []

    # Review count
    try:
        review_el = driver.find_element(
            By.XPATH, '//li[contains(@class, "scroll-to-reviews")]'
        )
        match = re.search(r'\((\d+)\)', review_el.get_attribute('textContent'))
        product['review_count'] = int(match.group(1)) if match else None
    except NoSuchElementException:
        product['review_count'] = None

    # Screen diagonal
    try:
        product['screen_diagonal'] = driver.find_element(
            By.XPATH, '//div[@id="br-characteristics"]//span[text()="Діагональ екрану"]/following-sibling::span'
        ).get_attribute('textContent').strip()
    except NoSuchElementException:
        product['screen_diagonal'] = None

    # Screen resolution
    try:
        product['screen_resolution'] = driver.find_element(
            By.XPATH, '//div[@id="br-characteristics"]//span[text()="Роздільна здатність екрану"]/following-sibling::span'
        ).get_attribute('textContent').strip()
    except NoSuchElementException:
        product['screen_resolution'] = None

    # Color
    try:
        product['color'] = driver.find_element(
            By.XPATH, '//div[@id="br-characteristics"]//span[text()="Колір"]/following-sibling::span'
        ).get_attribute('textContent').strip()
    except NoSuchElementException:
        product['color'] = None

    # Memory
    try:
        product['memory'] = driver.find_element(
            By.XPATH, '//div[@id="br-characteristics"]//span[contains(text(), "Вбудована пам")]/following-sibling::span'
        ).get_attribute('textContent').strip()
    except NoSuchElementException:
        product['memory'] = None

    # All specifications as dictionary
    specifications = {}
    try:
        chr_container = driver.find_element(By.XPATH, '//div[@id="br-characteristics"]')
        rows = chr_container.find_elements(By.XPATH, './/div[contains(@class, "br-pr-chr-item")]/div/div')
        for row in rows:
            spans = row.find_elements(By.XPATH, './span')
            if len(spans) >= 2:
                label = spans[0].get_attribute('textContent').strip()
                value = re.sub(r'\s{2,}', ' ', spans[1].get_attribute('textContent').strip())
                if label:
                    specifications[label] = value
    except NoSuchElementException:
        pass
    product['specifications'] = specifications

    # Print results
    print('=' * 60)
    print('RESULTS (Selenium):')
    print('=' * 60)
    pprint(product)

    # Save to database
    obj, created = Product.objects.get_or_create(
        product_code=product['product_code'],
        source='selenium',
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

except TimeoutException:
    print('Error: timed out waiting for element. Search may have returned no results.')

finally:
    driver.quit()
