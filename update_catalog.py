#!/usr/bin/env python3
"""Aplica a catalog.jsonl los datos dinámicos leídos de Tiendanube (precio, promo, stock).

Uso: python3 update_catalog.py dynamic.jsonl [nuevos.jsonl]

dynamic.jsonl: una línea por producto publicado:
  {"id":"123","v":[["variant_id", precio, promo_o_null, "in_stock|out_of_stock"], ...]}
nuevos.jsonl (opcional): productos nuevos con los campos completos del catálogo
  (id,name,url,brand,cats,seo,variants[{id,props,price,promo,avail}]).
Imprime un resumen JSON: productos sin imagen (para sacarles fotos), cambios, etc.
"""
import json, sys, os

cat = {}
order = []
for l in open('catalog.jsonl', encoding='utf-8'):
    if l.strip():
        p = json.loads(l); cat[p['id']] = p; order.append(p['id'])

dyn = {}
for l in open(sys.argv[1], encoding='utf-8'):
    if l.strip():
        d = json.loads(l); dyn[str(d['id'])] = d['v']

new_count = 0
if len(sys.argv) > 2 and os.path.exists(sys.argv[2]):
    for l in open(sys.argv[2], encoding='utf-8'):
        if l.strip():
            p = json.loads(l)
            if p['id'] not in cat:
                cat[p['id']] = p; order.append(p['id']); new_count += 1

if len(dyn) < 0.5 * len(order):
    sys.exit(f'ABORTO: dynamic.jsonl trae solo {len(dyn)} productos de {len(order)}; parece incompleto')

stats = dict(products=0, changed_variants=0, removed_products=0, new_products=new_count)
removed = [i for i in order if i not in dyn]
stats['removed_products'] = len(removed)
out = []
for pid in order:
    if pid not in dyn:
        continue
    p = cat[pid]; stats['products'] += 1
    byid = {v['id']: v for v in p['variants']}
    newv = []
    for vid, price, promo, avail in dyn[pid]:
        vid = str(vid)
        v = byid.get(vid, {'id': vid, 'props': {}})
        old = (v.get('price'), v.get('promo'), v.get('avail'))
        v['price'] = price or 0; v['promo'] = promo or None; v['avail'] = avail
        if old != (v['price'], v['promo'], v['avail']):
            stats['changed_variants'] += 1
        newv.append(v)
    p['variants'] = newv
    out.append(p)
with open('catalog.jsonl', 'w', encoding='utf-8') as fh:
    for p in out:
        fh.write(json.dumps(p, ensure_ascii=False, separators=(',', ':')) + '\n')

have = set(l.split('|')[0] for l in open('images.txt', encoding='utf-8') if l.strip())
need = [p['url'].rstrip('/').split('/')[-1] for p in out
        if p['url'].rstrip('/').split('/')[-1] not in have
        and any((v.get('price') or 0) > 0 and v.get('avail') == 'in_stock' for v in p['variants'])]
stats['need_images'] = need
print(json.dumps(stats, ensure_ascii=False))
