"""Task-specific Midgard layouts, preserving reviewed article facts and site services."""
from bs4 import BeautifulSoup


def adapt(html, slug):
    start = html.index('<main ')
    end = html.index('</main>', start) + len('</main>')
    soup = BeautifulSoup(html[start:end], 'html.parser')
    main = soup.main

    if not slug:
        from midgard_hub import compose
        compose(main)
    else:
        if main.select_one('#next'):
            main.select_one('#next').decompose()
        if slug == 'mac/' and main.select_one('#damaged'):
            main.select_one('#damaged')['class'] = ['command-section']
        if slug == 'equipment/' and main.select_one('#equip'):
            main.select_one('#equip')['class'] = ['equipment-route']

    for table in main.select('table'):
        headings = [th.get_text(' ', strip=True) for th in table.select('thead th')]
        for row in table.select('tbody tr'):
            for cell, heading in zip(row.select('td'), headings):
                cell['data-label'] = heading

    result = html[:start] + str(main) + html[end:]
    kind = 'midgard-home' if not slug else 'midgard-article task-' + slug.strip('/')
    return result.replace('guide-layout midgard-guide', 'guide-layout midgard-guide ' + kind)
