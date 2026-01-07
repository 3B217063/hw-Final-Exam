import sqlite3
import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from webdriver_manager.chrome import ChromeDriverManager


DB_PATH = "quotes.db"
START_URL = "http://quotes.toscrape.com/js/"
PAGES_TO_CRAWL = 5


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS quotes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            author TEXT NOT NULL,
            tags TEXT
        );
        """
    )
    conn.commit()
    conn.close()


def save_quote(text: str, author: str, tags: str):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO quotes (text, author, tags) VALUES (?, ?, ?);",
        (text, author, tags),
    )
    conn.commit()
    conn.close()


def build_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1280,800")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver


def wait_quotes_loaded(driver):
    WebDriverWait(driver, 10).until(
        EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".quote"))
    )


def parse_current_page(driver):
    wait_quotes_loaded(driver)
    quote_divs = driver.find_elements(By.CSS_SELECTOR, ".quote")

    results = []
    for q in quote_divs:
        text = q.find_element(By.CSS_SELECTOR, "span.text").text.strip()
        author = q.find_element(By.CSS_SELECTOR, "small.author").text.strip()
        tag_elems = q.find_elements(By.CSS_SELECTOR, "div.tags a.tag")
        tags = ",".join([t.text.strip() for t in tag_elems])
        results.append((text, author, tags))
    return results


def click_next(driver):
    next_links = driver.find_elements(By.CSS_SELECTOR, "li.next a")
    if not next_links:
        return False
    next_links[0].click()
    return True


def crawl():
    init_db()
    driver = build_driver()
    try:
        driver.get(START_URL)

        page = 1
        while page <= PAGES_TO_CRAWL:
            data = parse_current_page(driver)
            for text, author, tags in data:
                save_quote(text, author, tags)

            print(f"[pacho] Page {page} saved {len(data)} quotes")

            page += 1
            if page > PAGES_TO_CRAWL:
                break

            ok = click_next(driver)
            if not ok:
                break

            time.sleep(0.3)
            wait_quotes_loaded(driver)

        print("[pacho] Done.")
    finally:
        driver.quit()


if __name__ == "__main__":
    crawl()
