# -*- coding: utf-8 -*-
import unittest

from core import kit_free

FREE = 'https://wyresounds.com/b/4kQ2N'
TEMPLATES = {'description_template': 'Kit: {link}\n\n{chapters}'}


class KitFreeTest(unittest.TestCase):
    def test_same_code_on_both_domains(self):
        for host in ('payhip.com', 'wyresounds.com'):
            self.assertEqual(kit_free.free_url(f'https://{host}/b/C5d7D'), FREE)

    def test_line_goes_under_product_link(self):
        out = kit_free.apply(TEMPLATES, 'https://payhip.com/b/C5d7D')
        self.assertEqual(out['description_template'].split('\n')[1], kit_free.LINE.format(url=FREE))
        self.assertNotIn(FREE, TEMPLATES['description_template'])
        self.assertEqual(kit_free.apply(out, 'https://payhip.com/b/C5d7D'), out)

    def test_link_already_written_by_the_promo(self):
        link = 'https://payhip.com/b/C5d7D'
        out = kit_free.apply({'description_template': f'Full kit: {link}\nIG'}, link)
        self.assertEqual(out['description_template'].split('\n')[1], kit_free.LINE.format(url=FREE))

    def test_other_links_leave_templates_alone(self):
        for link in ('https://rkns.link/z9ose', 'https://wyresounds.com/b/h5CrM', '', None):
            self.assertIs(kit_free.apply(TEMPLATES, link), TEMPLATES)


if __name__ == '__main__':
    unittest.main()
