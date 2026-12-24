"""Study-only deck reset, isolation and persistence with a real browser origin."""
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':390,'height':850})
    page.set_default_timeout(8000)
    errors = []
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.route('**/*', lambda route: route.fulfill(path=root/'index.html',content_type='text/html')
               if route.request.url=='http://localhost/' else route.abort())
    page.goto('http://localhost/')
    page.click('#tabStudy')
    original = page.evaluate('JSON.stringify(words)')
    page.click('#studyReveal')
    page.click('[data-study-grade=again]')
    page.once('dialog', lambda d: d.dismiss())
    page.click('#freshMix')
    assert page.evaluate('Object.keys(studyRecords).length') == 1
    page.once('dialog', lambda d: d.accept())
    page.click('#freshMix')
    assert page.evaluate('Object.keys(studyRecords).length') == 0
    assert page.evaluate('new Set(studyWords().map(studyKey)).size') == 70
    number_order = page.evaluate('numberStudyCards.map(w=>Number(w.meaning))')
    assert sorted(number_order) == list(range(1, 21))
    assert number_order != list(range(1, 21))
    assert page.evaluate('numberStudyCards.every(w=>numberCards[Number(w.meaning)-1]===w)')
    assert page.evaluate('mixedCards.filter(w=>w.variety==="Indonesian").map(w=>w.practiceId).join() === indonesianCards.map(w=>w.practiceId).join()')
    assert page.evaluate('mixedCards.filter(w=>w.variety==="Classical Nahuatl").map(w=>Number(w.meaning))') == number_order
    assert page.inner_text('.study-prompt h3') == page.evaluate('numberStudyCards[0].word')
    page.click('#studyReveal')
    assert page.inner_text('.study-answer strong') == str(number_order[0])
    page.click('[data-study-grade=good]')
    assert page.inner_text('.study-prompt h3') == 'aku'
    page.click('#studyReveal')
    assert 'informal' in page.inner_text('.study-answer')
    page.click('[data-study-grade=easy]')
    assert page.evaluate('JSON.stringify(words)') == original
    page.reload()
    page.click('#tabStudy')
    assert page.input_value('#studyDeck') == 'mixed'
    new_order = page.evaluate('numberStudyCards.map(w=>Number(w.meaning))')
    assert sorted(new_order) == list(range(1, 21))
    assert new_order != number_order
    assert new_order != list(range(1, 21))
    assert page.evaluate('studyStatistics().known') == 2
    for deck, size in [('indonesian',50),('numbers',20)]:
        page.select_option('#studyDeck',deck)
        assert page.evaluate('studyWords().length') == size
        assert page.evaluate('studyStatistics().known') == 1
    page.select_option('#studyDirection','en-nh')
    assert page.inner_text('.study-prompt h3') == str(new_order[0])
    assert page.evaluate('studyWords().map(w=>Number(w.meaning))') == new_order
    assert page.evaluate('studyStatistics().known') == 0
    assert not errors, errors
    browser.close()
    print('PASS: practice decks')
