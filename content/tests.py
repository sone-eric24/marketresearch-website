"""Checks for the contact form's spam protection. Run with: python manage.py test"""
import time

from django.core import mail, signing
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from .forms import SIGNING_SALT
from .models import ContactMessage


def started_seconds_ago(seconds):
    return signing.dumps(int(time.time() - seconds), salt=SIGNING_SALT)


class ContactSpamTests(TestCase):
    def setUp(self):
        cache.clear()
        self.url = reverse("contact")

    def post(self, **changes):
        data = {
            "name": "Ada", "email": "ada@example.com", "phone": "", "subject": "Hello",
            "message": "I would like a market study.", "website": "",
            "started": started_seconds_ago(30),
        }
        data.update(changes)
        return self.client.post(self.url, data, REMOTE_ADDR="1.2.3.4")

    def test_page_includes_time_field(self):
        self.assertContains(self.client.get(self.url), 'name="started"')

    def test_real_message_is_saved_and_emailed(self):
        response = self.post()
        self.assertRedirects(response, self.url)
        self.assertEqual(ContactMessage.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)

    def test_honeypot_is_silently_dropped(self):
        response = self.post(website="http://spam.example")
        self.assertRedirects(response, self.url)  # looks like success to the robot
        self.assertEqual(ContactMessage.objects.count(), 0)
        self.assertEqual(len(mail.outbox), 0)

    def test_too_fast_is_silently_dropped(self):
        self.post(started=started_seconds_ago(0))
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_missing_or_fake_time_is_dropped(self):
        self.post(started="")
        self.post(started="12345")
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_too_many_links_shows_error(self):
        response = self.post(message="see http://a.com http://b.com www.c.com")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "no more than 2 links")
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_limit_per_hour(self):
        for _ in range(5):
            self.post()
        response = self.post()
        self.assertContains(response, "try again in an hour")
        self.assertEqual(ContactMessage.objects.count(), 5)
