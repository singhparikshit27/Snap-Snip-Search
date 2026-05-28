# visual_search.py
import os
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def search_image_on_web(image_path):
    print("[🌐] Starting Google Lens visual search...")

    try:
        options = Options()
        options.add_argument("--disable-infobars")
        options.add_argument("--start-maximized")
        options.add_argument("--disable-extensions")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)

        driver = webdriver.Chrome(options=options)
        driver.get("https://lens.google.com/upload")

        wait = WebDriverWait(driver, 10)  # Wait up to 10 seconds
        file_input = wait.until(EC.presence_of_element_located((By.XPATH, "//input[@type='file']")))
        file_input.send_keys(os.path.abspath(image_path))

        print("[✅] Image uploaded to Google Lens. Wait for results...")
        time.sleep(10)  # adjust as needed
        # driver.quit()

    except Exception as e:
        print("[❌] Visual search failed:", e)
        try:
            driver.quit()
        except:
            pass