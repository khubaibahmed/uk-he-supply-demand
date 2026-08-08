"""Registry of the published files the pipeline is built on.

Every entry points at an official publisher endpoint. UCAS serves its end of
cycle archives from opaque ``/media/<id>/download`` URLs, so the id is recorded
alongside the page it was taken from -- that page is the thing a human can
check when a link rots.
"""

from __future__ import annotations

from dataclasses import dataclass, field

UCAS_MEDIA = "https://www.ucas.com/media/{media_id}/download"
UCAS_PAGE = (
    "https://www.ucas.com/data-and-analysis/undergraduate-statistics-and-reports/"
    "{slug}"
)

EES_FILES = (
    "https://content.explore-education-statistics.service.gov.uk/api/releases/"
    "{release_id}/files"
)


@dataclass(frozen=True)
class Source:
    key: str
    filename: str
    url: str
    publisher: str
    landing_page: str
    description: str
    # Members of the archive the transform layer actually reads. Empty means
    # "extract nothing" -- the archive is kept for provenance only.
    members: tuple[str, ...] = field(default_factory=tuple)


def _ucas(key, filename, media_id, slug, description, members=()):
    return Source(
        key=key,
        filename=filename,
        url=UCAS_MEDIA.format(media_id=media_id),
        publisher="UCAS",
        landing_page=UCAS_PAGE.format(slug=slug),
        description=description,
        members=members,
    )


# The 2025 sector-level archive is the analysis base: it carries 2019-2025 in a
# single consistent methodology. The four earlier releases are fetched so the
# same cycle can be compared across vintages.
UCAS_2025_MEMBERS = (
    "UCAS end of cycle 2025 - Subject group (HECoS) applications offers.csv",
    "UCAS end of cycle 2025 - Subject group (HECoS) acceptances.csv",
    "UCAS end of cycle 2025 - Subject group (HECoS) acceptance route.csv",
    "UCAS end of cycle 2025 - Domicile applicants acceptances.csv",
    "UCAS end of cycle 2025 - Domicile applications offers.csv",
    "Technical notes and definitions.pdf",
)

SOURCES: tuple[Source, ...] = (
    _ucas(
        "ucas_eoc_2025",
        "eoc2025_sector_level.zip",
        "221586",
        "ucas-undergraduate-end-of-cycle-data-resources-2025",
        "Sector-level end of cycle data resources, 2025 cycle (covers 2019-2025).",
        UCAS_2025_MEMBERS,
    ),
    _ucas(
        "ucas_eoc_2024",
        "eoc2024_sector_level.zip",
        "150266",
        "ucas-undergraduate-end-cycle-data-resources-2024",
        "Sector-level end of cycle data resources, 2024 cycle.",
    ),
    _ucas(
        "ucas_eoc_2023",
        "eoc2023_sector_level.zip",
        "148066",
        "ucas-undergraduate-end-cycle-data-resources-2023",
        "Sector-level end of cycle data resources, 2023 cycle.",
    ),
    _ucas(
        "ucas_eoc_2022",
        "eoc2022_sector_level.zip",
        "145411",
        "ucas-undergraduate-end-cycle-data-resources-2022",
        "Sector-level end of cycle data resources, 2022 cycle (June update).",
    ),
    _ucas(
        "ucas_eoc_2021_acceptances",
        "eoc2021_acceptances.zip",
        "143086",
        "ucas-undergraduate-end-cycle-data-resources-2021",
        "Acceptances data resource, 2021 cycle (pre-HECoS release format).",
    ),
    _ucas(
        "ucas_eoc_2021_applications",
        "eoc2021_applications.zip",
        "140206",
        "ucas-undergraduate-end-cycle-data-resources-2021",
        "Applications data resource, 2021 cycle.",
    ),
    _ucas(
        "ucas_eoc_2021_offers",
        "eoc2021_offers.zip",
        "140211",
        "ucas-undergraduate-end-cycle-data-resources-2021",
        "Offers data resource, 2021 cycle.",
    ),
    Source(
        key="dfe_itt_census",
        filename="itt_census_2025-26.zip",
        url=EES_FILES.format(release_id="2fe4c0dd-4bef-43a1-8730-602d7029a4bb"),
        publisher="Department for Education",
        landing_page=(
            "https://explore-education-statistics.service.gov.uk/find-statistics/"
            "initial-teacher-training-census"
        ),
        description=(
            "Initial teacher training census 2025/26 -- new entrants and "
            "recruitment targets by subject, 2015/16 onwards."
        ),
        members=("data/table2_amended.csv", "data/table1_2_amended.csv"),
    ),
    Source(
        key="dfe_school_workforce",
        filename="school_workforce_2025.zip",
        url=EES_FILES.format(release_id="0e02d798-8f9a-4e5f-b6de-4ce8d914e87c"),
        publisher="Department for Education",
        landing_page=(
            "https://explore-education-statistics.service.gov.uk/find-statistics/"
            "school-workforce-in-england"
        ),
        description=(
            "School workforce in England 2025 -- secondary teacher vacancies by "
            "subject and subject taught by highest qualification."
        ),
        members=(
            "data/vacancies_secondary_classroom_teachers_subjects_nat_2010_2025.csv",
            "data/workforce_secondary_specialist_subjects_taught_2010_2025.csv",
        ),
    ),
)

BY_KEY = {s.key: s for s in SOURCES}


def ucas_sources() -> list[Source]:
    return [s for s in SOURCES if s.publisher == "UCAS"]


def dfe_sources() -> list[Source]:
    return [s for s in SOURCES if s.publisher == "Department for Education"]
