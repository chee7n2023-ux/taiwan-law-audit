"""Optional smoke tests for the offline browser UI. Requires Playwright and Chromium."""
import json, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'],headless=True)
    page=browser.new_page(viewport={'width':1280,'height':900},accept_downloads=True)
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content((ROOT/'Taiwan-Law-Audit.html').read_text(encoding='utf-8'),wait_until='load',timeout=60000);page.wait_for_selector('#search-results article')
    assert '1,101' in page.locator('#search-count').inner_text()
    page.fill('#q','V02-00145');assert '符合 1 筆' in page.locator('#search-count').inner_text();assert '人體生物資料庫管理條例' in page.locator('#search-results').inner_text()
    page.locator('#search-results summary').first.click();assert '違反第二十九條' in page.locator('#search-results').inner_text()
    page.locator('#search-results [data-review]').click();page.fill('#reviewer','test-reviewer');page.fill('#evidence-url','https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=L0020164');page.fill('#review-note','測試用：核對原文，法律效果仍待研究。');page.click('#save-review');assert '新增' in page.locator('#review-message').inner_text()
    with page.expect_download() as dl:page.click('#export-reviews')
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'review.json';dl.value.save_as(path);obj=json.loads(path.read_text());assert len(obj['records'])==1
        page.set_input_files('#import-review',str(path));page.wait_for_function("document.querySelector('#review-message').textContent.includes('略過 1 筆')")
        obj['records'][0]['id']='tampered';obj['records'][0]['evidence_hash']='fake';path.write_text(json.dumps(obj));page.set_input_files('#import-review',str(path));page.wait_for_function("document.querySelector('#review-message').textContent.includes('略過 1 筆')")
    page.click('[data-tab=impact]');page.fill('#law-search','規費法');page.fill('#article','10');page.click('#run-impact');s=page.locator('#impact-result').inner_text();assert '348' in s,s[:400]; print('Impact initial:',s[:200].replace('\n',' | '));page.check('#second');page.click('#run-impact');assert '第二層' in page.locator('#impact-result').inner_text()
    page.fill('#law-search','H0070001');page.fill('#article','2');page.select_option('#operation','delete');page.click('#run-impact');assert '強迫入學條例' in page.locator('#impact-result').inner_text()
    page.click('[data-tab=simulate]');page.select_option('#model','0');page.fill('#sim-value','5000000');assert '多個級距命中' in page.locator('#sim-result').inner_text();assert '10,000' in page.locator('#sim-result').inner_text() and '20,000' in page.locator('#sim-result').inner_text();page.fill('#sim-value','4999999');assert '單一級距命中' in page.locator('#sim-result').inner_text();page.select_option('#model','1');page.fill('#sim-value','499');assert '10,000' in page.locator('#sim-result').inner_text();page.click('#sim-plus');assert '40,000' in page.locator('#sim-result').inner_text()
    page.click('[data-tab=versions]');page.click('#load-example');assert '強迫入學' in page.locator('#version-source').inner_text();assert '2023-06-21' in page.locator('#history-result').inner_text();assert '主管機關' in page.locator('#diff-result').inner_text();page.fill('#old-text','測試甲');page.fill('#new-text','測試乙');page.click('#compare');assert page.locator('#diff-result .removed').inner_text()=='甲'
    page.set_viewport_size({'width':390,'height':844});page.click('[data-tab=search]');page.fill('#q','');assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth');page.screenshot(path=str(ROOT/'docs/workbench-mobile.png'),full_page=False)
    page.set_viewport_size({'width':1280,'height':900});page.screenshot(path=str(ROOT/'docs/workbench-desktop.png'),full_page=False)
    assert not errors,errors
    browser.close()
print('PASS: search / full text / review create + export + import validation / impact + second layer / two simulations / version compare / mobile layout; no JS page errors')
