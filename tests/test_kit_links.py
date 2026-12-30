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

    def test_rekonise_to_paid_link_drops_free_wording(self):
        old = ('Download for free: https://rkns.link/z9ose\n\nIG\n\nIf you use this loops\n\n'
               '-The terms are 50/50\n\nTags')
        new = kit_links.update_description(old)
        self.assertEqual(new.split('\n')[0],
                         'Get the Full Loop Kit: https://wyresounds.com/b/Pxb7E')
        self.assertIn('https://wyresounds.com/b/SWYyK', new)
        self.assertNotIn('50/50', new)
        self.assertEqual(kit_links.update_description(new), new)

    def test_free_payhip_kit_stays_free(self):
        new = kit_links.update_description('Download for free: https://rkns.link/o7d1y\n-The terms are 50/50')
        self.assertEqual(new, 'Download for free: https://wyresounds.com/b/jRGDp\n-The terms are 50/50')

    def test_templates_of_a_paid_kit(self):
        templates = {'description_template': '🆓 Download for free: {link}',
                     'title_template': '(FREE) Guitar Sample Pack'}
        out = kit_links.paid_templates(templates, 'https://wyresounds.com/b/vuAL0')
        self.assertEqual(out['title_template'], '(FREE) Guitar Sample Pack')
        self.assertEqual(out['description_template'], '🎸 Get the Full Loop Kit: {link}')
        self.assertIs(kit_links.paid_templates(templates, 'https://wyresounds.com/b/jRGDp'), templates)

    def test_free_goes_back_to_the_title(self):
        title = kit_links.update_title('Guitar Sample Pack "MIDNIGHT" (4 loops)')
        self.assertEqual(title, '(FREE) Guitar Sample Pack "MIDNIGHT" (4 loops)')
        self.assertEqual(kit_links.update_title(title), title)

    def test_expired_sale_keeps_link_and_demo(self):
        block = kit_promo.block({'percent': 20, 'code': 'X', 'end': '2026-12-31'}, {}, PAID)
        text = kit_links.update_description(block + '\n\nIG')
        self.assertEqual(kit_promo.strip_block(text),
                         f'🎸 Get the Full Loop Kit: {PAID}\n{DEMO}\n\nIG')


if __name__ == '__main__':
    unittest.main()
