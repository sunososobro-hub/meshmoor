import json, os, shutil, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from base import tags

class Library(unittest.TestCase):
    def test_every_tag_is_in_the_table_and_nature_is_tagged(self):
        self.assertEqual(tags.collect(ROOT)[1], [])
    def test_the_inventory_has_the_same_tags(self):
        self.assertEqual(json.load(open(os.path.join(ROOT, 'catalog.json'), encoding='utf8')).get('tags'), tags.collect(ROOT)[0], 'run python3 tools/catalog.py --update')
    def test_the_turtle_is_found_from_every_side(self):
        for asked in (['sea'], ['海底', '動物'], ['turtle', 'taiwan'], ['龜']):
            self.assertIn('styles/modern/realistic/nature/sea/green_turtle.glb', [p for p, _, _ in tags.find(ROOT, asked)], asked)
    def test_no_word_is_used_twice(self):
        w = [x for row in tags.words(ROOT).values() for pair in row.items() for x in pair]; self.assertEqual(len(w), len(set(w)))

class Rules(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.d); os.makedirs(self.d + '/docs'); os.makedirs(self.d + '/styles/a/b')
        shutil.copy(ROOT + '/docs/tree-rules.md', self.d + '/docs'); subprocess.run(['git', 'init', '-q', self.d], check=True)
    def bad(self, cat, *t):
        json.dump({'categories': {cat: {'items': {'x': {'file': 'x.glb', 'zh': '某物', 'tags': list(t)}}}}}, open(self.d + '/styles/a/b/index.json', 'w')); return tags.collect(self.d)[1]
    def test_good(self): self.assertEqual(self.bad('nature', 'sea', 'animal', 'fish', 'taiwan'), [])
    def test_a_word_outside_the_table_is_red(self): self.assertEqual(len(self.bad('street', 'ocean')), 1)
    def test_twice_is_red(self): self.assertEqual(len(self.bad('street', 'sea', 'sea')), 1)
    def test_nature_without_its_kind_is_red(self): self.assertEqual(len(self.bad('nature', 'sea', 'animal')), 1); self.assertEqual(len(self.bad('nature')), 2)
    def test_others_may_go_without(self): self.assertEqual(self.bad('street'), [])
    def test_an_unknown_word_cannot_be_asked_for(self): self.assertRaises(KeyError, tags.find, self.d, ['ocean'])

if __name__ == '__main__': unittest.main()
