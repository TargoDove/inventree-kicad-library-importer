"""Run via Django shell only on a disposable, migrated practice database."""

import hashlib
from pathlib import Path

from common.models import Parameter
from company.models import Company, ManufacturerPart
from django.contrib.contenttypes.models import ContentType
from django.db import connection, transaction
from part.models import Part

from inventree_kicad_library_importer.guided import LEGACY
from inventree_kicad_library_importer.library_import import templates
from inventree_kicad_library_importer.models import ImportProfile, ImportProfileSet

if Path(connection.settings_dict["NAME"]).stem != "ikli_practice":
    raise RuntimeError("Use a disposable database named ikli_practice")
raw = Path("Practice.kicad_sym").read_bytes()
keys = ["P-clean", "P-recheck", "P-conflict", "P-outside"]
with transaction.atomic():
    if Part.objects.filter(name__in=keys).exists():
        raise RuntimeError("Practice parts already exist")
    maker = Company.objects.get(name="Example Components", is_manufacturer=True)
    cat = Part.objects.get(name="C-100n").category
    config = dict(
        manufacturer="Manufacturer",
        mpn="MPN",
        description="Description",
        category=cat.name,
        mappings=[["Voltage", "Rated voltage"]],
        rules=dict(
            mode="ANY",
            enabled=True,
            priority=100,
            conditions=[["Symbol name", "Equals", k] for k in keys[:-1]],
        ),
    )
    profile = ImportProfile.objects.create(
        name="Practice technical", configuration=config
    )
    group = ImportProfileSet.objects.create(name="Practice migration")
    group.profiles.add(profile)
    for key in keys:
        rec = dict(
            library_id="Practice",
            source_id="Practice:" + key,
            manufacturer=maker.name,
            mpn="Practice-" + key,
            part_fields={"description": "100 nF"},
            parameters={"Rated voltage": "16 V"},
            dirty_source=key == "P-recheck",
            source_sha256=hashlib.sha256(raw).hexdigest(),
            commit="a" * 40,
        )
        part = Part.objects.create(
            name=key,
            description="Changed locally" if key == "P-conflict" else "100 nF",
            category=cat,
            purchaseable=True,
            metadata={LEGACY: rec},
        )
        ManufacturerPart.objects.create(part=part, manufacturer=maker, MPN=rec["mpn"])
        Parameter.objects.create(
            model_type=ContentType.objects.get_for_model(Part),
            model_id=part.pk,
            template=templates().get(name="Rated voltage"),
            data="16 V",
        )
print("Practice SHA-256", hashlib.sha256(raw).hexdigest())
