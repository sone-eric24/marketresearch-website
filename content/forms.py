import re
import time

from django import forms
from django.core import signing

from .models import ContactMessage

# --- Spam protection settings -------------------------------------------------------
# A real person needs at least a few seconds to fill in the form. Robots are instant.
MIN_SECONDS_TO_FILL = 3
# Spam messages are usually full of links. Real messages rarely have more than one or two.
MAX_LINKS = 2
LINK_PATTERN = re.compile(r"https?://|www\.", re.IGNORECASE)
SIGNING_SALT = "contact-form-started"


def make_start_token():
    """A tamper-proof note of *when* the form was shown, put in a hidden field."""
    return signing.dumps(int(time.time()), salt=SIGNING_SALT)


class ContactForm(forms.ModelForm):
    # Hidden "honeypot" field: people never see it, spam robots fill it in.
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={
        "tabindex": "-1", "autocomplete": "off"}))
    # Hidden field holding the time the page was shown (signed, so it can't be faked).
    started = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = ContactMessage
        fields = ["name", "email", "phone", "subject", "message"]
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "phone": forms.TextInput(attrs={"autocomplete": "tel", "inputmode": "tel"}),
            "message": forms.Textarea(attrs={"rows": 6, "aria-describedby": "id_message-hint"}),
        }
        labels = {
            "name": "Your name",
            "email": "Email address",
            "phone": "Phone or WhatsApp (optional)",
            "subject": "What is it about?",
            "message": "How can we help?",
        }
        help_texts = {
            "message": "A few lines about your project, your goals and your timeline are enough.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # True when the message looks like it came from a robot. The view then
        # pretends everything went fine, but doesn't save or email it.
        self.is_spam = False
        if not self.is_bound:
            self.fields["started"].initial = make_start_token()

    def clean_message(self):
        message = self.cleaned_data.get("message", "")
        if len(LINK_PATTERN.findall(message)) > MAX_LINKS:
            raise forms.ValidationError(
                f"Please include no more than {MAX_LINKS} links. You can send us more by email.")
        return message

    def clean(self):
        cleaned = super().clean()
        # 1. The hidden trap field was filled in: only robots do that.
        if cleaned.get("website"):
            self.is_spam = True
        # 2. The time check: missing, faked, or sent too quickly after the page loaded.
        try:
            shown_at = signing.loads(cleaned.get("started") or "", salt=SIGNING_SALT)
            if time.time() - shown_at < MIN_SECONDS_TO_FILL:
                self.is_spam = True
        except signing.BadSignature:
            self.is_spam = True
        return cleaned
