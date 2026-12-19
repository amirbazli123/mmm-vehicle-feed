#!/usr/bin/env python3
"""Build the ChatGPT (OpenAI Business Hub) product feed from the Google vehicle feed.

Input : mmm_google_vehicle_listings_feed.tsv  (source of truth, refreshed from DealerCenter)
Output: mmm_chatgpt_vehicle_feed.csv          (stable filename = stable feed URL)

ChatGPT required fields: item_id, title, description, url, brand, seller_name,
image_url, availability, price. The Google feed has no description or seller_name,
so both are generated here from fields already in the feed. Nothing is invented:
every sentence uses only year/make/model/trim/mileage/color/price/store.

Usage: python3 build_chatgpt_feed.py [input.tsv] [output.csv]
Exit code 1 if any required field is empty on any row (fail closed).
"""
import csv
import sys

SRC = sys.argv[1] if len(sys.argv) > 1 else 'mmm_google_vehicle_listings_feed.tsv'
DST = sys.argv[2] if len(sys.argv) > 2 else 'mmm_chatgpt_vehicle_feed.csv'

STORES = {
    'LV': ('Million Mile Motors Lawrenceville', 'Lawrenceville, GA', '(678) 855-7259'),
    'MAR': ('Million Mile Motors Marietta', 'Marietta, GA', '(678) 856-8953'),
}
HEADER = ['item_id', 'title', 'description', 'url', 'brand', 'seller_name',
          'image_url', 'availability', 'price', 'condition', 'vin', 'mileage',
          'color', 'store_location', 'additional_image_urls',
          'target_countries', 'store_country']


def clean(v):
    return (v or '').strip()


def build_row(r):
    store = clean(r.get('custom_label_0')) or clean(r['id']).split('-')[0]
    seller, city, phone = STORES.get(store, ('Million Mile Motors', 'Georgia', ''))
    title = clean(r.get('title'))
    mileage = clean(r.get('mileage'))
    color = clean(r.get('color')).title()
    price = clean(r.get('price'))
    parts = [f"{title} at {seller} in {city}."]
    if mileage:
        parts.append(f"Mileage: {mileage}.")
    if color:
        parts.append(f"Exterior color: {color}.")
    parts.append("Used vehicle. Call the store to confirm availability and visit for a test drive.")
    if phone:
        parts.append(f"Phone: {phone}.")
    return {
        'item_id': clean(r['id']),
        'title': title,
        'description': ' '.join(parts),
        'url': clean(r.get('link')),
        'brand': clean(r.get('brand')).title(),
        'seller_name': seller,
        'image_url': clean(r.get('image_link')),
        'availability': clean(r.get('availability')) or 'in_stock',
        'price': price,
        'condition': clean(r.get('condition')) or 'used',
        'vin': clean(r.get('vin')),
        'mileage': mileage,
        'color': color,
        'store_location': city,
        'additional_image_urls': clean(r.get('additional_image_link')),
        'target_countries': 'US',
        'store_country': 'US',
    }


def main():
    with open(SRC, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    out = [build_row(r) for r in rows]
    required = ['item_id', 'title', 'description', 'url', 'brand',
                'seller_name', 'image_url', 'availability', 'price']
    bad = [o['item_id'] for o in out if any(not o[k] for k in required)]
    ids = [o['item_id'] for o in out]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    with open(DST, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=HEADER)
        w.writeheader()
        w.writerows(out)
    # One file per store, so each ChatGPT business profile lists only its own cars.
    base = DST[:-4] if DST.endswith('.csv') else DST
    for key, seller in (('marietta', STORES['MAR'][0]), ('lawrenceville', STORES['LV'][0])):
        part = [o for o in out if o['seller_name'] == seller]
        with open(f'{base}_{key}.csv', 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=HEADER)
            w.writeheader()
            w.writerows(part)
        print(f'{key.upper()} ROWS:', len(part))
    print('ROWS:', len(out))
    print('MISSING-REQUIRED:', bad if bad else 'none')
    print('DUPLICATE-IDS:', dup if dup else 'none')
    if bad or dup:
        sys.exit(1)


if __name__ == '__main__':
    main()
