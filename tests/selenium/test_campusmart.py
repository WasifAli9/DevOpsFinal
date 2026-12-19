import os
import time
from datetime import datetime
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = os.getenv("BASE_URL", "http://localhost:8081")
SCREENSHOT_DIR = os.getenv("SCREENSHOT_DIR", "screenshots")


@pytest.fixture
def driver():
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    options = Options()
    chrome_bin = os.getenv("CHROME_BIN")
    if chrome_bin and os.path.exists(chrome_bin) and "chromium-browser" not in chrome_bin:
        options.binary_location = chrome_bin
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1280,1200")
    browser = webdriver.Chrome(options=options)
    browser.implicitly_wait(5)
    yield browser
    browser.quit()


def save_screenshot(driver, name):
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = os.path.join(SCREENSHOT_DIR, f"{name}-{stamp}.png")
    driver.save_screenshot(path)
    return path


def test_home_page_loads(driver):
    driver.get(BASE_URL)
    assert "CampusMart" in driver.title
    heading = driver.find_element(By.TAG_NAME, "h1")
    assert heading.text == "CampusMart"


def test_login_and_view_products(driver):
    driver.get(BASE_URL)
    driver.find_element(By.ID, "loginUsername").clear()
    driver.find_element(By.ID, "loginUsername").send_keys("student")
    driver.find_element(By.ID, "loginPassword").clear()
    driver.find_element(By.ID, "loginPassword").send_keys("student123")
    driver.find_element(By.ID, "loginBtn").click()
    WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.ID, "shopSection"))
    )
    welcome = driver.find_element(By.ID, "welcomeText").text
    assert "Demo Student" in welcome
    products = driver.find_elements(By.CLASS_NAME, "product")
    assert len(products) >= 1


def test_place_order_workflow(driver):
    driver.get(BASE_URL)
    driver.find_element(By.ID, "loginUsername").clear()
    driver.find_element(By.ID, "loginUsername").send_keys("student")
    driver.find_element(By.ID, "loginPassword").clear()
    driver.find_element(By.ID, "loginPassword").send_keys("student123")
    driver.find_element(By.ID, "loginBtn").click()
    WebDriverWait(driver, 20).until(
        lambda browser: len(Select(browser.find_element(By.ID, "productSelect")).options) > 0
    )
    Select(driver.find_element(By.ID, "productSelect")).select_by_index(0)
    driver.execute_script("document.getElementById('quantityInput').value = '1';")
    order_btn = driver.find_element(By.ID, "orderBtn")
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", order_btn)
    order_btn.click()
    WebDriverWait(driver, 20).until(
        EC.text_to_be_present_in_element((By.ID, "orderMessage"), "Order placed")
    )
    message = driver.find_element(By.ID, "orderMessage").text
    assert "Order placed" in message
    WebDriverWait(driver, 10).until(
        lambda browser: len(browser.find_elements(By.CSS_SELECTOR, "#orderList li")) >= 1
    )
    orders = driver.find_elements(By.CSS_SELECTOR, "#orderList li")
    assert len(orders) >= 1


def test_invalid_login(driver):
    driver.get(BASE_URL)
    driver.find_element(By.ID, "loginUsername").clear()
    driver.find_element(By.ID, "loginUsername").send_keys("student")
    driver.find_element(By.ID, "loginPassword").clear()
    driver.find_element(By.ID, "loginPassword").send_keys("wrong-password")
    driver.find_element(By.ID, "loginBtn").click()
    time.sleep(1)
    message = driver.find_element(By.ID, "loginMessage").text
    assert "invalid" in message.lower()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        driver = item.funcargs.get("driver")
        if driver is not None:
            save_screenshot(driver, item.name)
