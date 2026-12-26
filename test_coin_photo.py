import base64
import io
import os
import unittest
from unittest.mock import patch, Mock
from flask import Flask
from PIL import Image
from coin_photo import photo_api


class PhotoTests(unittest.TestCase):
    def setUp(self):
        import coin_photo
        coin_photo._requests.clear()
        app = Flask(__name__)
        app.register_blueprint(photo_api)
        self.client = app.test_client()
        buf = io.BytesIO()
        Image.new('RGB', (20, 20)).save(buf, format='PNG')
        self.image = {'mime_type': 'image/png', 'image_data': base64.b64encode(buf.getvalue()).decode()}
        self.env = patch.dict(os.environ, {'ANTHROPIC_API_KEY':'test'})
        self.env.start()
        self.addCleanup(self.env.stop)

    @patch('coin_photo.requests.post')
    def test_two_sides_one_call_and_review(self, post):
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = {'stop_reason':'end_turn','content':[{'type':'text','text':'{"candidates":[{"country":"Canada","title":"5 Cents","year":1900,"certain":true}]}'}]}
        r = self.client.post('/api/coin-identify-images', json={'images':[self.image, self.image]})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json['status'], 'review')
        post.assert_called_once()
        content=post.call_args.kwargs['json']['messages'][0]['content']
        self.assertEqual(sum(b['type']=='image' for b in content), 2)
        self.assertEqual(r.json['provider'], 'claude')
        self.assertEqual(r.headers['Cache-Control'], 'no-store')
        self.assertNotIn('image_data', r.get_data(as_text=True))

    @staticmethod
    def reply(title, year=None, status=200, country='Greece', certain=True):
        import json
        m = Mock(status_code=status)
        m.json.return_value = {'stop_reason':'end_turn','content':[{'type':'text','text':json.dumps(
            {'candidates':[{'country':country,'title':title,'year':year,'certain':certain}]})}]}
        return m

    @patch('coin_photo.requests.post')
    def test_theme_fixes_the_year(self, post):
        for title, year in (('2 Euro - 2500 Years since the Battle of Thermopylae', 2020),
                            ('2 Euro Commemorative - Battle of Marathon', 2010),
                            ('2 Euro - Constantin Carathéodory', 2023), ('2 Euro - Special Olympics Athens', 2011),
                            ('2 Euro - Olympic Games Athens', 2004), ('2 Euro - 35 Years of the Erasmus Programme', 2022)):
            with self.subTest(title=title):
                post.reset_mock(); post.return_value = self.reply(title)
                c = self.client.post('/api/coin-identify-images', json={'images':[self.image, self.image]}).json['candidates'][0]
                self.assertEqual((c['year'], c['year_from_design']), (year, True))
                post.assert_called_once()

    def test_theme_year_is_never_guessed(self):
        from coin_photo import year_from_theme
        for country, title in (('Greece', '2 Euro'), ('Greece', '10 Euro - Battle of Thermopylae'),
                               ('Italy', '2 Euro - Constitution'), ('Greece', '2 Euro Cent - Revolution'),
                               ('Greece', '2 Drachmai - Revolution'), ('Greece', '2 Euro - Marathon and Thermopylae')):
            self.assertIsNone(year_from_theme(country, title), (country, title))

    @patch('coin_photo.requests.post')
    def test_stronger_model_only_when_the_year_is_missing(self, post):
        post.side_effect = [self.reply('2 Euro'), self.reply('2 Euro - Europa and the bull', 2002)]
        r = self.client.post('/api/coin-identify-images', json={'images':[self.image, self.image]})
        self.assertEqual(r.json['candidates'][0]['year'], 2002)
        models = [c.kwargs['json']['model'] for c in post.call_args_list]
        self.assertEqual(len(models), 2); self.assertNotEqual(*models)

    @patch('coin_photo.requests.post')
    def test_wrong_country_is_corrected_by_the_stronger_model(self, post):
        # Real case: Greek letters read as Cyrillic -> "Bulgaria 2 Euro".
        for first in (self.reply('2 Euro', country='Bulgaria', certain=False),
                      self.reply('2 Euro', 2020, country='Bulgaria'),       # Bulgaria: euro only since 2026
                      self.reply('2 Euro', 2026, country='Bulgaria', certain=False)):
            post.reset_mock()
            post.side_effect = [first, self.reply('2 Euro - Battle of Thermopylae')]
            c = self.client.post('/api/coin-identify-images', json={'images':[self.image, self.image]}).json['candidates'][0]
            self.assertEqual((c['country'], c['year']), ('Greece', 2020))
        post.reset_mock()
        post.side_effect = [self.reply('2 Euro', country='Bulgaria', certain=False), self.reply('2 Euro - Europa and the bull')]
        c = self.client.post('/api/coin-identify-images', json={'images':[self.image, self.image]}).json['candidates'][0]
        self.assertEqual((c['country'], c['year']), ('Greece', None))

    @patch('coin_photo.requests.post')
    def test_unavailable_first_model_falls_back(self, post):
        post.side_effect = [Mock(status_code=404), self.reply('5 Drachmai', 1976)]
        r = self.client.post('/api/coin-identify-images', json={'images':[self.image, self.image]})
        self.assertEqual((r.status_code, r.json['candidates'][0]['year']), (200, 1976))

    @patch('coin_photo.requests.post')
    def test_deduced_year_is_marked(self, post):
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = {'stop_reason':'end_turn','content':[{'type':'text','text':
            '{"candidates":[{"country":"Greece","title":"2 Euro","year":2020,"year_from_design":true},'
            '{"country":"Greece","title":"2 Euro","year":null,"year_from_design":true},'
            '{"country":"Greece","title":"2 Euro","year":2002}]}'}]}
        r = self.client.post('/api/coin-identify-images', json={'images':[self.image, self.image]})
        self.assertEqual([c['year_from_design'] for c in r.json['candidates']], [True, False, False])

    @patch('coin_photo.requests.post')
    def test_invalid_uploads_make_no_paid_call(self, post):
        for images in [[self.image], [self.image, {'mime_type':'image/png','image_data':'bogus'}]]:
            self.assertEqual(self.client.post('/api/coin-identify-images', json={'images':images}).status_code, 400)
        post.assert_not_called()

    @patch('coin_photo.requests.post')
    def test_disabled_makes_no_call(self, post):
        with patch.dict(os.environ, {'ANTHROPIC_API_KEY':''}):
            self.assertEqual(self.client.post('/api/coin-identify-images', json={}).status_code, 503)
        post.assert_not_called()

    @patch('coin_photo.requests.post')
    def test_permission_failure_is_explicit(self, post):
        post.return_value = Mock(status_code=403)
        r = self.client.post('/api/coin-identify-images', json={'images':[self.image, self.image]})
        self.assertEqual(r.status_code, 503)
        self.assertIn('does not have access', r.json['error'])

    @patch('coin_photo.requests.post')
    def test_malformed_ai_output_is_not_a_match(self, post):
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = {'stop_reason':'end_turn','content':[{'type':'text','text':'not JSON'}]}
        r=self.client.post('/api/coin-identify-images', json={'images':[self.image,self.image]})
        self.assertEqual(r.status_code,503)

    @patch('coin_photo.requests.post')
    def test_no_match_is_not_an_error(self, post):
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = {'stop_reason':'end_turn','content':[{'type':'text','text':'{"candidates":[]}'}]}
        r=self.client.post('/api/coin-identify-images', json={'images':[self.image,self.image]})
        self.assertEqual(r.json['status'],'no_match')


if __name__ == '__main__':
    unittest.main()
