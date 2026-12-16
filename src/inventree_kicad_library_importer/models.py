import uuid

from django.db import models


class ImportProfile(models.Model):
    """Shared library field mappings, independent of the imported parts."""

    name = models.CharField(max_length=100, unique=True)
    configuration = models.JSONField()
    revision = models.PositiveIntegerField(default=1)

    class Meta:
        app_label = "inventree_kicad_library_importer"
        ordering = ["name"]
        permissions = [("manage_importprofile", "Manage shared KiCad import profiles")]
        constraints = [
            models.UniqueConstraint(
                models.functions.Lower("name"), name="ikli_profile_name_ci"
            )
        ]

    def __str__(self):
        return self.name


class ImportPreference(models.Model):
    """Each user can choose one default shared profile."""

    user = models.OneToOneField("auth.User", on_delete=models.CASCADE)
    profile = models.ForeignKey(ImportProfile, on_delete=models.CASCADE)

    class Meta:
        app_label = "inventree_kicad_library_importer"


class ImportProfileSet(models.Model):
    """Named collection of shared profiles for one library convention."""

    name = models.CharField(max_length=100, unique=True)
    profiles = models.ManyToManyField(ImportProfile, related_name="profile_sets")
    revision = models.PositiveIntegerField(default=1)

    class Meta:
        app_label = "inventree_kicad_library_importer"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                models.functions.Lower("name"), name="ikli_set_name_ci"
            )
        ]

    def __str__(self):
        return self.name


class SetPreference(models.Model):
    user = models.OneToOneField("auth.User", on_delete=models.CASCADE)
    profile_set = models.ForeignKey(ImportProfileSet, on_delete=models.CASCADE)

    class Meta:
        app_label = "inventree_kicad_library_importer"


class SourceLibrary(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120, unique=True)
    generation = models.PositiveIntegerField(default=0)
    head = models.CharField(max_length=64, blank=True)

    class Meta:
        app_label = "inventree_kicad_library_importer"


class SourceSnapshot(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    library = models.ForeignKey(SourceLibrary, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    reviewer = models.ForeignKey("auth.User", on_delete=models.PROTECT)
    digest = models.CharField(max_length=64)
    parent = models.CharField(max_length=64, blank=True)
    generation = models.PositiveIntegerField()
    evidence = models.JSONField()
    plan = models.JSONField()
    started = models.BooleanField(default=False)

    class Meta:
        app_label = "inventree_kicad_library_importer"


class SourceEntry(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    library = models.ForeignKey(SourceLibrary, on_delete=models.PROTECT)
    key = models.CharField(max_length=255)
    variant = models.JSONField(default=dict)

    class Meta:
        app_label = "inventree_kicad_library_importer"
        constraints = [
            models.UniqueConstraint(fields=["library", "key"], name="ikli_current_key")
        ]


class HistoricalKey(models.Model):
    library = models.ForeignKey(SourceLibrary, on_delete=models.PROTECT)
    entry = models.ForeignKey(SourceEntry, on_delete=models.PROTECT)
    key = models.CharField(max_length=255)

    class Meta:
        app_label = "inventree_kicad_library_importer"
        constraints = [
            models.UniqueConstraint(fields=["library", "key"], name="ikli_reserved_key")
        ]


class CatalogueLink(models.Model):
    entry = models.OneToOneField(SourceEntry, on_delete=models.PROTECT)
    part = models.ForeignKey("part.Part", on_delete=models.PROTECT)
    primary = models.ForeignKey("company.ManufacturerPart", on_delete=models.PROTECT)
    identity = models.JSONField()
    alias = models.JSONField(default=dict)

    class Meta:
        app_label = "inventree_kicad_library_importer"


class AcceptedField(models.Model):
    part = models.ForeignKey("part.Part", on_delete=models.PROTECT)
    library = models.ForeignKey(SourceLibrary, on_delete=models.PROTECT)
    field = models.CharField(max_length=512)
    baseline = models.JSONField()

    class Meta:
        app_label = "inventree_kicad_library_importer"
        constraints = [
            models.UniqueConstraint(fields=["part", "field"], name="ikli_field_owner")
        ]


class ReviewEvent(models.Model):
    snapshot = models.ForeignKey(SourceSnapshot, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    target = models.PositiveIntegerField()
    receipt = models.CharField(max_length=100, unique=True, null=True)
    resolution = models.JSONField()

    class Meta:
        app_label = "inventree_kicad_library_importer"
