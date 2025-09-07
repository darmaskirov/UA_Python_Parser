import csv, time
from urllib.parse import urljoin
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from webdriver_manager.chrome import ChromeDriverManager

START_URL = "https://pc.dfbiu.com/category2?code=game"
LOGIN_URL = "https://pc.dfbiu.com/login"
USERNAME = "test228"
PASSWORD = "test228"

def get_driver():
    opts = Options()
    opts.add_argument("--start-maximized")
    return webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=opts)

def do_login(driver):
    driver.get(LOGIN_URL)
    try:
        # Ждём поля логина
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='text'], input[name*='user']"))
        )
    except TimeoutException:
        print("[!] Форма логина не найдена")
        return False

    # ищем поля
    try:
        user_input = driver.find_element(By.CSS_SELECTOR, "input[type='text'], input[name*='user']")
        pass_input = driver.find_element(By.CSS_SELECTOR, "input[type='password']")
        user_input.clear()
        user_input.send_keys(USERNAME)
        pass_input.clear()
        pass_input.send_keys(PASSWORD)

        # кнопка входа
        login_btn = driver.find_element(By.CSS_SELECTOR, "button, input[type='submit']")
        login_btn.click()
        time.sleep(3)
    except Exception as e:
        print(f"[!] Ошибка при вводе логина: {e}")
        return False

    return True

def scroll_all(driver):
    last = 0
    while True:
        driver.execute_script("window.scrollBy(0, 1200);")
        time.sleep(0.25)
        h = driver.execute_script("return document.body.scrollHeight")
        if h == last:
            break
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

        title = (a.text or "").strip()
        img = None
        try:
            img_el = a.find_element(By.CSS_SELECTOR, "img")
            img = img_el.get_attribute("src") or img_el.get_attribute("data-src")
        except Exception:
            pass

        rows.append({"title": title or None, "href": href, "img": img or None})
    return rows

def click_next(driver):
    try:
        nxt = driver.find_element(By.CSS_SELECTOR, ".el-pagination .btn-next")
        if nxt.is_enabled() and nxt.get_attribute("disabled") is None:
            nxt.click()
            return True
    except Exception:
        pass
    try:
        active = driver.find_element(By.CSS_SELECTOR, ".el-pagination .is-active")
        nxt_num = active.find_element(By.XPATH, "following-sibling::*[contains(@class,'number')][1]")
        nxt_num.click()
        return True
    except Exception:
        return False

def main():
    driver = get_driver()

    if not do_login(driver):
        print("[!] Логин не удался")
        driver.quit()
        return

    driver.get(START_URL)

    try:
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, ".el-card, a[href*='launch']")))
    except TimeoutException:
        print("[!] Игры не загрузились")
        driver.quit()
        return

    all_rows, seen = [], set()
    page = 1
    while True:
        print(f"[+] Страница {page}")
        scroll_all(driver)
        rows = collect_cards(driver)
        for r in rows:
            if r["href"] not in seen:
                seen.add(r["href"])
                all_rows.append(r)
        if not click_next(driver):
            break
        time.sleep(1.0)
        page += 1

    driver.quit()

    with open("games_links.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["title", "href", "img"])
        w.writeheader()
        w.writerows(all_rows)

    print(f"[✓] Собрано игр: {len(all_rows)}. Файл: games_links.csv")

if __name__ == "__main__":
    main()
