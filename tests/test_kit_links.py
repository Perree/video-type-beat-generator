# -*- coding: utf-8 -*-
import unittest

from core import kit_free, kit_links, kit_promo

PAID = 'https://payhip.com/b/C5d7D'
DEMO = kit_free.LINE.format(url='https://wyresounds.com/b/4kQ2N')


class KitLinksTest(unittest.TestCase):
    def test_demo_under_paid_link_and_new_email_link(self):
        old = f'Kit: {PAID}\nFree: https://free.wyresounds.com/starter\nStore: https://wyresounds.com/'
        new = kit_links.update_description(old)
        self.assertEqual(new.split('\n'), [f'Kit: {PAID}', DEMO, f'Free: {kit_links.EMAIL_URL}',
                                           'Store: https://wyresounds.com/'])
        self.assertEqual(kit_links.update_description(new), new)

    def test_pack_without_demo_keeps_only_paid_link(self):
        text = 'Kit: https://wyresounds.com/b/h5CrM'
        self.assertEqual(kit_links.update_description(text), text)

    def test_expired_sale_keeps_link_and_demo(self):
        block = kit_promo.block({'percent': 20, 'code': 'X', 'end': '2026-12-31'}, {}, PAID)
        text = kit_links.update_description(block + '\n\nIG')
        self.assertEqual(kit_promo.strip_block(text),
                         f'🎸 Get the Full Loop Kit: {PAID}\n{DEMO}\n\nIG')


if __name__ == '__main__':
    unittest.main()
