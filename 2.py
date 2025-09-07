# file: grab_games.py
import csv, time
from urllib.parse import urljoin
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

START_URL = "https://pc.dfbiu.com/category2?code=game"

def get_driver():
    opts = Options()
    opts.add_argument("--start-maximized")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--no-sandbox")
    # Если хочешь без окна — раскомментируй:
    # opts.add_argument("--headless=new")
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=opts)

def wait_cards(driver):
    # Пробуем несколько характерных селекторов (сайт похож на Element UI)
    sels = [
        ".el-row .el-card",           # карточки Element UI
        ".game-list .el-card",
        ".game-list a[href]",         # fallback по ссылкам
        "a[href*='launch']",          # часто ссылки игр ведут на launch.html
    ]
    for sel in sels:
        try:
            WebDriverWait(driver, 8).until(EC.presence_of_element_located((By.CSS_SELECTOR, sel)))
            return sel
        except Exception:
            continue
    return None

def scroll_all(driver):
    last = 0
    while True:
        driver.execute_script("window.scrollBy(0, 1200);")
        time.sleep(0.25)
        h = driver.execute_script("return document.body.scrollHeight")
        if h == last: break
        last = h

def collect_cards(driver):
    anchors = driver.find_elements(By.CSS_SELECTOR,
        "a[href*='launch'], .el-card a[href], .game-list a[href], .card a[href]"
    )
    rows, seen = [], set()
    for a in anchors:
        href = (a.get_attribute("href") or "").strip()
        if not href or href in seen: 
            continue
        seen.add(href)

        # заголовок — текст ссылки или подпись рядом
        title = (a.text or "").strip()
        if not title:
            try:
                cap = a.find_element(By.XPATH, ".//following::*[self::div or self::span or self::p][1]")
                title = (cap.text or "").strip()
            except Exception:
                pass

        # картинка
        img = None
        try:
            img_el = a.find_element(By.CSS_SELECTOR, "img")
            img = (img_el.get_attribute("src") or img_el.get_attribute("data-src") or "").strip()
        except Exception:
            pass

        rows.append({"title": title or None, "href": href, "img": img or None})
    return rows

def click_next(driver):
    """
    Пагинация Element UI:
      - номера страниц: .el-pagination .number
      - активный: .el-pagination .is-active
      - кнопка далее: .el-pagination .btn-next
    """
    # 1) пробуем «Далее»
    try:
        nxt = driver.find_element(By.CSS_SELECTOR, ".el-pagination .btn-next")
        if nxt.is_enabled() and nxt.get_attribute("disabled") is None:
            nxt.click()
            return True
    except Exception:
        pass

    # 2) пробуем следующий номер после активного
    try:
        active = driver.find_element(By.CSS_SELECTOR, ".el-pagination .is-active")
        # следующий li после активного
        nxt_num = active.find_element(By.XPATH, "following-sibling::*[contains(@class,'number')][1]")
        nxt_num.click()
        return True
    except Exception:
        return False

def main():
    driver = get_driver()
    driver.get(START_URL)

    sel = wait_cards(driver)
    if not sel:
        print("Карточки не обнаружены. Возможно, требуется логин.")
        driver.quit()
        return

    all_rows, seen = [], set()
    page = 1
    while True:
        print(f"[+] Страница {page}")
        scroll_all(driver)
        rows = collect_cards(driver)
        # дедуп по href
        for r in rows:
            key = r["href"]
            if key not in seen:
                seen.add(key)
                all_rows.append(r)

        # попытка перейти дальше
        if not click_next(driver):
            break
        time.sleep(0.8)
        page += 1

    driver.quit()

    with open("games_links.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["title", "href", "img"])
        w.writeheader()
        w.writerows(all_rows)

    print(f"Собрано игр: {len(all_rows)}. Файл: games_links.csv")

if __name__ == "__main__":
    main()
