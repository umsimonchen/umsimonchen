import unittest
import xml.etree.ElementTree as ET
from update import collect, gallery_svg, TITLE


def issue(number, author='artist', body='ARTWORK_V1\n' + 'a' * 1024, labels=(), **kwargs):
    return dict(number=number, user={'login': author}, title=TITLE,
                created_at=f'2026-11-29T00:00:{number:02d}Z', body=body,
                labels=[{'name': name} for name in labels], **kwargs)


class GalleryTests(unittest.TestCase):
    def test_only_valid_drawings_are_displayed(self):
        issues = [issue(1), issue(2, body='invalid'), issue(3, body='ARTWORK_V1\n' + '0'*1024),
                  issue(4, labels=['visitor-art-hidden']), issue(5, pull_request={})]
        self.assertEqual([r['issue'] for r in collect(issues)], [1])

    def test_daily_limit_does_not_exclude_other_artists(self):
        self.assertEqual([r['issue'] for r in collect([issue(i) for i in range(1, 5)] + [issue(5, 'other')])], [5, 3, 2, 1])

    def test_profile_preview_is_limited_but_history_is_not(self):
        records = collect([issue(i, f'artist{i}') for i in range(1, 15)])
        svg = gallery_svg(records)
        ET.fromstring(svg)
        self.assertEqual(len(records), 14)
        self.assertIn('@artist14', svg)
        self.assertNotIn('@artist1<', svg)

    def test_untrusted_text_cannot_add_svg_elements(self):
        svg = gallery_svg(collect([issue(1, '<evil/>')]))
        root = ET.fromstring(svg)
        self.assertFalse(any('evil' in element.tag for element in root.iter()))


if __name__ == '__main__':
    unittest.main()
