"""Enlaces individuales de Payhip para Melodic Saint, no para otros canales.

BeatOps escribe payhip_links.json en la carpeta Dropbox de este experimento.
Solo se devuelve un enlace con derechos confirmados y ficha accesible (no borrador).
"""
import re

from core import kit_cloud

STORE = 'https://payhip.com/MelodicSaint'
CATALOG_PATH = '/Music Production Stuff/AI Beats - Testing/payhip_links.json'
PRODUCT = re.compile(r'https://payhip\.com/b/[A-Za-z0-9]{3,32}')
HASH = re.compile(r'[0-9a-f]{64}')


def load(dbx, path=CATALOG_PATH):
    if path != CATALOG_PATH:
        raise ValueError('Payhip catalog must be in the Melodic Saint experiment folder')
    data, _ = kit_cloud.read_json_rev(path, dbx=dbx)
    if data is None:
        return {}
    if (not isinstance(data, dict) or data.get('version') != 2 or data.get('store') != STORE
            or not isinstance(data.get('products'), dict)):
        raise ValueError('invalid Melodic Saint Payhip catalog')
    products = data['products']
    urls = [sale_link({'id': identity}, products) for identity in products]
    ready = [url for url in urls if url]
    if len(set(ready)) != len(ready):
        raise ValueError('duplicate Melodic Saint Payhip product URL')
    return products


def sale_link(beat, products):
    """La identidad del beat debe ser el content_hash devuelto por Dropbox."""
    identity = beat.get('id')
    if not isinstance(identity, str) or not HASH.fullmatch(identity):
        return None
    entry = products.get(identity)
    if (not isinstance(entry, dict) or entry.get('content_hash') != identity
            or entry.get('commercial_rights_confirmed') is not True
            or entry.get('status') != 'ready' or entry.get('visibility') != 'publicly_accessible'
            or entry.get('sale_link_verified') is not True
            or entry.get('public_metadata_matches_local') is False
            or entry.get('verification_method') not in ('automated_public','manual_seller')):
        return None
    url = entry.get('product_url')
    return url if isinstance(url, str) and PRODUCT.fullmatch(url) else None


def with_links(beats, dbx, *, required=False, path=CATALOG_PATH):
    """En modo de venta, excluye beats sin ficha lista; en pruebas conserva el catálogo."""
    products = load(dbx, path)
    rows = [dict(beat, payhip_url=sale_link(beat, products)) for beat in beats]
    return [beat for beat in rows if beat['payhip_url']] if required else rows
