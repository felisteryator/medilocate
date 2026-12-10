from django.conf import settings
from django.core.files.storage import FileSystemStorage


class PrivateDocumentStorage(FileSystemStorage):
    """Local storage with no generated public URL for application evidence."""

    def __init__(self, *args, **kwargs):
        # Leave the location lazy so tests and deployments can override MEDIA_ROOT.
        kwargs.setdefault("location", None)
        kwargs.setdefault("base_url", None)
        super().__init__(*args, **kwargs)

    def url(self, name):
        raise ValueError("Application documents do not have public URLs.")
