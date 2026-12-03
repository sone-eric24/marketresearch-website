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


class CareersTests(TestCase):
    """The careers page shows open jobs only. The first job comes from a migration."""

    def make_job(self, slug, **changes):
        from datetime import timedelta

        from django.utils import timezone

        from .models import Job
        data = {"title": slug, "slug": slug, "summary": "Test job",
                "deadline": timezone.now() + timedelta(days=3)}
        data.update(changes)
        return Job.objects.create(**data)

    def test_open_job_is_listed_with_apply_email(self):
        job = self.make_job("open-job", email_subject="Enquêteur – Ville – Profil A ou B")
        self.assertContains(self.client.get(reverse("job_list")), "open-job")
        page = self.client.get(job.get_absolute_url())
        self.assertContains(page, "mailto:researchdirector@ws-marketresearch.com?subject=")

    def test_job_past_deadline_is_hidden(self):
        from datetime import timedelta

        from django.utils import timezone
        job = self.make_job("old-job", deadline=timezone.now() - timedelta(minutes=1))
        self.assertNotContains(self.client.get(reverse("job_list")), "old-job")
        page = self.client.get(job.get_absolute_url())
        self.assertContains(page, "Applications for this offer are closed")
        self.assertNotContains(page, "mailto:researchdirector")

    def test_unpublished_job_is_hidden(self):
        job = self.make_job("draft-job", is_published=False)
        self.assertNotContains(self.client.get(reverse("job_list")), "draft-job")
        self.assertEqual(self.client.get(job.get_absolute_url()).status_code, 404)

    def test_seeded_field_collector_job_exists(self):
        from .models import Job
        job = Job.objects.get(slug="enqueteurs-collecte-de-donnees-decembre-2026")
        self.assertEqual(job.profiles.count(), 2)
        self.assertEqual(job.apply_email, "researchdirector@ws-marketresearch.com")
