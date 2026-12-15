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
