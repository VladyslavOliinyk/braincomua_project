# brain.com.ua Product Parser

Web scraper for [brain.com.ua](https://brain.com.ua) online store built with Django and PostgreSQL.
Parses product data (smartphones) using three different approaches.

## Parsers

| # | Script | Method | Description |
|---|--------|--------|-------------|
| 1 | `1_parse_requests_bs4.py` | Requests + BS4 | Direct URL access, parses static HTML |
| 2 | `2_parse_selenium.py` | Selenium | Browser automation, searches and navigates to product |
| 3 | `3_parse_playwright.py` | Playwright | Browser automation, searches and navigates to product |

## Collected Data

- Product title, manufacturer, color, memory
- Price (regular and sale)
- Product code, review count
- Screen diagonal and resolution
- All product photos (URLs)
- Full specifications (as dictionary)

## Setup

### Prerequisites

- Python 3.10+
- PostgreSQL
- Chrome browser (for Selenium/Playwright)

### Installation

```bash
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

pip install -r requirements.txt
playwright install chromium
```

### Database

Create a PostgreSQL database and configure `.env`:

```bash
cp .env.example .env
# Edit .env with your database credentials
```

Run migrations:

```bash
python manage.py migrate
```

### Usage

Run scripts from the `modules/` directory:

```bash
cd modules
python 1_parse_requests_bs4.py
python 2_parse_selenium.py
python 3_parse_playwright.py
```

Each script parses product data and saves it to the database via Django ORM.

## Project Structure

```
braincomua_project/
    braincomua_project/     # Django settings
    parser_app/             # App with Product model
    modules/                # Parser scripts
        load_django.py      # Django ORM loader for standalone scripts
        1_parse_requests_bs4.py
        2_parse_selenium.py
        3_parse_playwright.py
    results/                # CSV export from database
    manage.py
```

## Tech Stack

- Django + PostgreSQL (ORM and data storage)
- Requests + BeautifulSoup4 + lxml (static parsing)
- Selenium + WebDriver Manager (browser automation)
- Playwright (browser automation)
