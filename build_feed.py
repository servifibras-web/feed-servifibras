#!/usr/bin/env python3
"""Arma el feed de productos de Servifibras para ChatGPT (formato OpenAI Product Feed, CSV)."""
import csv, glob, json, re, sys, html, os

DATA = os.getcwd()  # catalog.jsonl e images.txt en la carpeta de trabajo
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DATA, 'feed.csv')
IMG_PREFIX = 'https://acdn-us.mitiendanube.com/stores/322/143/products/'
IMG_SUFFIX = '-1024-1024.webp'
STORE = 'https://www.tiendaservifibras.com'

# --- árbol de categorías (id -> (nombre, padre, visible)) ---
CATS = {
 5356647:('Kits para empezar',0,1),37891537:('Para Principiantes',5356647,1),37891538:('Para intermedios',5356647,1),37891539:('Por proyecto',5356647,1),
 5356648:('Resinas y Cauchos',0,1),5532127:('Resina Epoxi',5356648,1),5532126:('Resinas poliéster',5356648,1),
 22681648:('Cauchos de Silicona para Moldes',5356648,1),38419893:('Cauchos Base Platino (adición)',22681648,1),38419894:('Cauchos Base estaño (condensación)',22681648,1),
 5532141:('Pigmentos',0,1),5532142:('Pigmentos sólidos',5532141,1),5532143:('Pigmentos Perlados',5532141,1),5532144:('Pigmentos Metalizados',5532141,1),
 5532145:('Pigmentos Fluorescentes',5532141,1),5532171:('Pigmentos fosforescentes',5532141,1),5532172:('Pigmentos traslúcidos',5532141,1),
 28220962:('Pigmentos Termocrómicos',5532141,1),30103401:('Glitter',5532141,1),30211020:('Combos de pigmentos',5532141,1),
 22681805:('Moldes de caucho',0,1),35930052:('Moldes Mesas',22681805,1),35930053:('Moldes Bijouterie',22681805,1),38467974:('Moldes Decoración / Home',22681805,1),
 35038221:('Accesorios',0,1),5532132:('Herramientas y Resiners',0,1),31591030:('Cursos',0,1),
 35058401:('Laminados de Fibra de vidrio y Herrajes',0,1),35108092:('Herrajes, Cierres, Punteras, Bisagras',35058401,1),35108118:('Laminados',35108092,1),
 5532131:('Fibras y tejidos',0,1),40608501:('Pintura para piletas - Gelcoat',0,1),10823152:('Video Instructivos',0,1),
 42569545:('Arte y Manualidades',0,0),42569550:('Resinas epoxi para arte',42569545,0),42569551:('Resina UV y poliéster cristal',42569545,0),
 42569552:('Cauchos de silicona para moldes',42569545,0),42569553:('Moldes de silicona',42569545,0),42569554:('Pigmentos y glitter',42569545,0),
 42569555:('Herramientas y accesorios',42569545,0),42569556:('Kits para empezar',42569545,0),42569557:('Cursos e instructivos',42569545,0),
 42569546:('Industria y Construcción',0,0),42569558:('Pintura para piletas y gelcoat',42569546,0),42569559:('Poliéster, catalizadores y aditivos',42569546,0),
 42569560:('Epoxi para pisos',42569546,0),42569561:('Fibra de vidrio y carbono',42569546,0),42569562:('Laminados PRFV y herrajes',42569546,0),
 42569563:('Herramientas de laminado',42569546,0),
 42569547:('Mayoristas',0,0),42569564:('Resina epoxi por volumen',42569547,0),42569565:('Cauchos de silicona por volumen',42569547,0),
 42569566:('Pigmentos para reventa',42569547,0),42569567:('Fibra en rollos y pallets',42569547,0),42569568:('Packs por cantidad',42569547,0),
}
# categorías promocionales (no describen el producto)
SKIP = {42338909,42425363,42425364,42425365,42427693,42445228,42557620,42569547,42569564,42569565,42569566,42569567,42569568}


def path(cid):
    out = []
    while cid and cid in CATS:
        out.append(CATS[cid][0]); cid = CATS[cid][1]
    return list(reversed(out))


def depth(cid):
    return len(path(cid))


def product_category(cats):
    """Ruta de categoría más profunda y descriptiva; prefiere categorías visibles en la web."""
    cand = [c for c in cats if c in CATS and c not in SKIP]
    if not cand:
        return ''
    vis = [c for c in cand if CATS[c][2]]
    pool = vis or cand
    best = max(pool, key=lambda c: (depth(c), -c))
    return ' > '.join(path(best))


def clean_brand(b):
    b = (b or '').strip()
    low = b.lower()
    if not b or low.startswith('servifibras'):
        return 'Servifibras'
    fix = {'hemmel': 'Hemmel', 'el galgo': 'El Galgo', 'resiners': 'Resiners', 'bta': 'BTA',
           'crossmaster': 'Crossmaster', 'hogar actual': 'Hogar Actual', 'parsecs': 'Parsecs',
           'smooth on': 'Smooth-On', 'termohigrometro': 'Servifibras',
           'hamilton professional brand': 'Hamilton Professional Brand'}
    return fix.get(low, b)


def plain(s):
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))
    return re.sub(r'\s+', ' ', s).strip()


def clean_name(n):
    # marca siempre "Servifibras" (sin F mayúscula) y sin ruido de plantilla
    n = re.sub(r'(?i)servifibras', 'Servifibras', n)
    return re.sub(r'\s+', ' ', n).strip()


def images():
    m = {}
    p = os.path.join(DATA, 'images.txt')
    if os.path.exists(p):
        for line in open(p, encoding='utf-8'):
            line = line.strip()
            if not line:
                continue
            parts = line.split('|')
            slug, paths = parts[0], [x for x in parts[1:] if x]
            m[slug] = [IMG_PREFIX + x + IMG_SUFFIX for x in paths]
    return m


def main():
    imgs = images()
    prods = []
    for line in open(os.path.join(DATA, 'catalog.jsonl'), encoding='utf-8'):
        if line.strip():
            prods.append(json.loads(line))
    seen = set(); rows = []; stats = dict(products=0, no_variants=0, no_image=0, zero_price=0, rows=0)
    cols = ['item_id', 'title', 'description', 'url', 'brand', 'seller_name', 'seller_url', 'image_url',
            'additional_image_urls', 'availability', 'price', 'sale_price', 'condition', 'product_category',
            'group_id', 'listing_has_variations', 'variant_dict', 'offer_id', 'is_eligible_search',
            'target_countries', 'store_country']
    for p in prods:
        if p['id'] in seen:
            continue
        seen.add(p['id']); stats['products'] += 1
        slug = p['url'].rstrip('/').split('/')[-1]
        im = imgs.get(slug, [])
        if not im:
            stats['no_image'] += 1
            continue  # image_url es obligatorio
        vs = [v for v in p['variants'] if (v.get('price') or 0) > 0]
        stats['zero_price'] += len(p['variants']) - len(vs)
        if not vs:
            stats['no_variants'] += 1
            continue
        multi = len(p['variants']) > 1 and any(v.get('props') for v in vs)
        name = clean_name(p['name'])
        cat = product_category(p.get('cats', []))
        brand = clean_brand(p.get('brand'))
        base = plain(p.get('seo')) or name
        for v in vs:
            props = v.get('props') or {}
            opt = ', '.join(f'{k}: {val}' for k, val in props.items())
            title = f'{name} - {opt}' if (multi and opt) else name
            if len(title) > 150:
                title = title[:147].rstrip() + '...'
            avail = v.get('avail') or v.get('stock_availability') or 'unknown'
            if avail not in ('in_stock', 'out_of_stock'):
                avail = 'in_stock' if avail in ('available', 'in stock') else 'unknown'
            st = v.get('stock')
            if st is not None and st <= 0:
                avail = 'out_of_stock'
            desc_parts = [base]
            if multi and opt:
                desc_parts.append(f'Presentación: {opt}.')
            if cat:
                desc_parts.append(f'Categoría: {cat.replace(" > ", " / ")}.')
            tail = 'Vendido por Servifibras, importador y distribuidor de resinas, fibras y cauchos en Caseros, Buenos Aires.'
            if 'envíos a todo el país' not in ' '.join(desc_parts).lower():
                tail += ' Envíos a todo el país.'
            desc_parts.append(tail)
            desc = ' '.join(desc_parts)[:4990]
            price = f"{float(v['price']):.2f} ARS"
            promo = v.get('promo')
            sale = f'{float(promo):.2f} ARS' if promo and 0 < float(promo) < float(v['price']) else ''
            url = p['url'] + (f"?variant={v['id']}" if multi else '')
            row = dict(
                item_id=str(v['id']), title=title, description=desc, url=url, brand=brand,
                seller_name='Servifibras', seller_url=STORE, image_url=im[0],
                additional_image_urls=','.join(x.replace(',', '%2C') for x in im[1:4]),
                availability=avail, price=price, sale_price=sale, condition='new', product_category=cat,
                group_id=str(p['id']) if multi else '', listing_has_variations='true' if multi else '',
                variant_dict=json.dumps(props, ensure_ascii=False) if multi else '',
                offer_id=str(v['id']), is_eligible_search='true',
                target_countries=json.dumps(['AR']), store_country='AR')
            rows.append(row)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=cols, quoting=csv.QUOTE_MINIMAL, lineterminator='\n')
        w.writeheader(); w.writerows(rows)
    stats['rows'] = len(rows)
    print(json.dumps(stats))


main()
