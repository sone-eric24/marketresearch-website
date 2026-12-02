"""
Posts the first job: field data collectors (enquêteurs) for a study on cement and
building materials, December 2026.

It runs on every database, new or old, and does nothing if the job is already there.
New jobs don't need a migration: add them in the admin under Content > Jobs.
"""
import datetime
from zoneinfo import ZoneInfo

from django.db import migrations

SLUG = "enqueteurs-collecte-de-donnees-decembre-2026"

JOB = {
    "title": "Enquêteurs recherchés",
    "subtitle": "Field data collectors wanted · Décembre 2026",
    "summary": (
        "Objectif de l’étude : mesurer la satisfaction et la perception des professionnels "
        "du ciment et des matériaux de construction au Cameroun."
    ),
    "locations": "Yaoundé, Douala, Bafoussam, Bertoua, Bamenda, Buéa",
    "apply_email": "researchdirector@ws-marketresearch.com",
    "apply_instructions": "Envoyez votre CV et vos attestations / diplômes à :",
    "email_subject": "Enquêteur – Ville – Profil A ou B",
    # 5 December 2026 at 12:00, Cameroon time
    "deadline": datetime.datetime(2026, 12, 5, 12, 0, tzinfo=ZoneInfo("Africa/Douala")),
    "is_published": True,
}

PROFILES = [
    {
        "label": "Profil A",
        "title": "Enquêteurs expérimentés",
        "description": "Expérience en collecte de données quantitatives en face-à-face, "
                       "avec une application mobile.",
        "requirement": "Smartphone Android",
        "order": 1,
    },
    {
        "label": "Profil B",
        "title": "Connaisseurs du bâtiment",
        "description": "Vous avez étudié ou travaillé dans le bâtiment ou la vente de matériaux "
                       "de construction, et vous savez échanger avec des commerçants et des "
                       "entreprises.",
        "requirement": "Anglais requis à Bamenda et Buéa",
        "order": 2,
    },
]


def add_job(apps, schema_editor):
    Job = apps.get_model("content", "Job")
    JobProfile = apps.get_model("content", "JobProfile")
    if Job.objects.filter(slug=SLUG).exists():
        return
    job = Job.objects.create(slug=SLUG, **JOB)
    for profile in PROFILES:
        JobProfile.objects.create(job=job, **profile)


def remove_job(apps, schema_editor):
    apps.get_model("content", "Job").objects.filter(slug=SLUG).delete()


class Migration(migrations.Migration):
    dependencies = [("content", "0006_jobs")]
    operations = [migrations.RunPython(add_job, remove_job)]
