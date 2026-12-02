"""
The website's content. Everything here can be edited in the admin
(http://yoursite/manage-ws/).

Fields called "body" hold HTML. Only trusted admin users can edit them.
"""
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags


class Category(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class PublishedArticleManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(
            is_published=True, published_at__lte=timezone.now()
        )


class Article(models.Model):
    """A blog article / market insight."""

    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    category = models.ForeignKey(
        Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="articles"
    )
    excerpt = models.TextField(blank=True, help_text="Short summary shown in the article list.")
    meta_description = models.CharField(
        max_length=300, blank=True, help_text="Description shown by Google (about 155 characters)."
    )
    body = models.TextField(help_text="Article text in HTML.")
    featured_image = models.FileField(upload_to="uploads/%Y/%m/", blank=True)
    published_at = models.DateTimeField(default=timezone.now)
    is_published = models.BooleanField(default=True)

    objects = models.Manager()
    published = PublishedArticleManager()

    class Meta:
        ordering = ["-published_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("article_detail", args=[self.slug])

    @property
    def reading_minutes(self):
        words = len(strip_tags(self.body).split())
        return max(1, round(words / 200))


class Service(models.Model):
    """A service, told as a short client story: challenge, then journey, then outcome."""

    ICON_CHOICES = [
        ("compass", "Compass (market entry)"),
        ("target", "Target (marketing research)"),
        ("chart", "Chart (business intelligence)"),
        ("chat", "Speech bubbles (consultation)"),
        ("shield", "Shield (compliance)"),
        ("megaphone", "Megaphone (digital marketing)"),
        ("heart", "Heart (nonprofits)"),
        ("clipboard", "Clipboard (field data collection)"),
        ("search", "Magnifying glass (other research)"),
    ]

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    icon = models.CharField(max_length=20, choices=ICON_CHOICES, default="search")
    summary = models.TextField(blank=True, help_text="One or two sentences for the services list.")
    headline = models.CharField(
        max_length=255, blank=True,
        help_text="The client's situation in one sentence. Shown at the top of the service page.")
    challenge = models.TextField(
        blank=True, help_text="Chapter 1, the challenge: the problem the client faces (plain text).")
    journey = models.TextField(
        blank=True,
        help_text="Chapter 2, the journey: one step per line, written as "
                  "'Step title: what happens'.")
    outcome = models.TextField(
        blank=True, help_text="Chapter 3, the outcome: what the client walks away with (plain text).")
    body = models.TextField(help_text="What's included, in HTML. Shown after the story.")
    order = models.PositiveIntegerField(default=0, help_text="Lower numbers appear first.")

    class Meta:
        ordering = ["order", "title"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("service_detail", args=[self.slug])

    @property
    def journey_steps(self):
        """The journey as a list of (title, text) pairs, one per non-empty line."""
        steps = []
        for line in self.journey.splitlines():
            line = line.strip()
            if not line:
                continue
            title, _, text = line.partition(":")
            steps.append((title.strip(), text.strip()) if text else ("", title.strip()))
        return steps


class CaseStudy(models.Model):
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    categories = models.CharField(max_length=255, blank=True, help_text="Comma-separated.")
    summary = models.TextField(blank=True)
    body = models.TextField(help_text="Case study text in HTML.")
    featured_image = models.FileField(upload_to="uploads/%Y/%m/", blank=True)
    published_at = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name_plural = "case studies"
        ordering = ["-published_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("casestudy_detail", args=[self.slug])

    @property
    def category_list(self):
        return [c.strip() for c in self.categories.split(",") if c.strip()]


class FAQ(models.Model):
    question = models.CharField(max_length=255)
    answer = models.TextField(help_text="Answer in HTML.")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "FAQ"
        verbose_name_plural = "FAQs"
        ordering = ["order"]

    def __str__(self):
        return self.question


class ContactMessage(models.Model):
    """Messages sent through the contact form."""

    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True)
    subject = models.CharField(max_length=150)
    message = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name}: {self.subject}"


class OpenJobManager(models.Manager):
    """Jobs shown on the careers page: published, and the deadline has not passed."""

    def get_queryset(self):
        now = timezone.now()
        return super().get_queryset().filter(is_published=True).filter(
            models.Q(deadline__isnull=True) | models.Q(deadline__gt=now)
        )


class Job(models.Model):
    """A job offer on the careers page (/careers/). Add new ones in the admin."""

    title = models.CharField(max_length=200, help_text="For example: Enquêteurs recherchés.")
    slug = models.SlugField(
        max_length=200, unique=True,
        help_text="The end of the page address. Filled in for you from the title.")
    subtitle = models.CharField(
        max_length=255, blank=True,
        help_text="Optional short line under the title, for example: Field data collectors wanted.")
    summary = models.TextField(
        help_text="One or two sentences shown in the list of jobs and at the top of the job page.")
    description = models.TextField(
        blank=True,
        help_text="Optional extra details (plain text). Leave an empty line between paragraphs.")
    locations = models.CharField(
        max_length=255, blank=True,
        help_text="Cities, separated by commas. For example: Yaoundé, Douala, Bafoussam.")
    apply_email = models.EmailField(
        default="researchdirector@ws-marketresearch.com",
        help_text="Where candidates send their application.")
    apply_instructions = models.CharField(
        max_length=255, blank=True,
        default="Envoyez votre CV et vos attestations / diplômes à :",
        help_text="What candidates should send, shown above the email address.")
    email_subject = models.CharField(
        max_length=200, blank=True,
        help_text="Subject candidates must use. It is filled in for them when they click the email.")
    deadline = models.DateTimeField(
        null=True, blank=True,
        help_text="Date and time (Cameroon time) when applications close. The job disappears "
                  "from the careers page after this. Leave empty for no deadline.")
    is_published = models.BooleanField(
        default=True, help_text="Untick to hide the job without deleting it.")
    created_at = models.DateTimeField(default=timezone.now)

    objects = models.Manager()
    open = OpenJobManager()

    class Meta:
        ordering = ["deadline", "-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("job_detail", args=[self.slug])

    @property
    def is_open(self):
        return self.is_published and (self.deadline is None or self.deadline > timezone.now())

    @property
    def location_list(self):
        return [c.strip() for c in self.locations.split(",") if c.strip()]


class JobProfile(models.Model):
    """One kind of candidate a job is looking for (for example Profil A, Profil B)."""

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="profiles")
    label = models.CharField(max_length=60, help_text="For example: Profil A.")
    title = models.CharField(max_length=200, help_text="For example: Enquêteurs expérimentés.")
    description = models.TextField(help_text="Who you are looking for (plain text).")
    requirement = models.CharField(
        max_length=200, blank=True,
        help_text="Optional key requirement, shown with a tick. For example: Smartphone Android.")
    order = models.PositiveIntegerField(default=0, help_text="Lower numbers appear first.")

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.label}: {self.title}"
