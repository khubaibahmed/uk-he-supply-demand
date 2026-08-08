"""Analysis subject groups, defined against the HECoS CAH hierarchy.

UCAS publishes subject at two levels: CAH1 (22 broad groups) and CAH3 (167
detailed lines). CAH1 is convenient but wrong for several of the groups this
analysis needs -- "medicine and dentistry" bundles dentistry in with medicine,
and "physical sciences" bundles forensic and archaeological sciences in with
physics and chemistry. Where CAH1 is the wrong shape the group is defined by
listing CAH3 lines instead.

Every group therefore records the level it is built at and the exact codes it
covers, and ``definitions_table`` renders that back out so the dashboard can
show its own working.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd

CODE_RE = re.compile(r"\((CAH[0-9][0-9](?:-[0-9]{2}){0,2})\)")

# Group families drive ordering and the "focus vs comparator" split, not colour.
STEM = "STEM"
HEALTH = "Health"
SOCIAL = "Social sciences"
ARTS = "Arts and humanities"
OTHER = "Other"


@dataclass(frozen=True)
class SubjectGroup:
    key: str
    label: str
    level: str  # "cah1" or "cah3"
    codes: tuple[str, ...]
    family: str
    focus: bool  # part of the core discipline comparison
    note: str


GROUPS: tuple[SubjectGroup, ...] = (
    SubjectGroup(
        key="computing",
        label="Computing",
        level="cah1",
        codes=("CAH11",),
        family=STEM,
        focus=True,
        note=(
            "Whole of CAH11: computer science, software engineering, artificial "
            "intelligence, information systems and technology, computer games "
            "and animation, business computing."
        ),
    ),
    SubjectGroup(
        key="physical_sciences",
        label="Physical sciences",
        level="cah3",
        codes=(
            "CAH07-01-01",  # physics
            "CAH07-01-02",  # astronomy
            "CAH07-02-01",  # chemistry
            "CAH07-04-01",  # physical sciences (non-specific)
            "CAH07-04-04",  # natural sciences (non-specific)
        ),
        family=STEM,
        focus=True,
        note=(
            "Physics, astronomy and chemistry plus the two non-specific physical "
            "science lines. Deliberately excludes CAH07-04-02 forensic and "
            "archaeological sciences and CAH07-04-03 sciences (non-specific), "
            "which the CAH1 group would otherwise sweep in."
        ),
    ),
    SubjectGroup(
        key="engineering",
        label="Engineering",
        level="cah3",
        codes=(
            "CAH10-01-01",  # engineering (non-specific)
            "CAH10-01-02",  # mechanical
            "CAH10-01-03",  # production and manufacturing
            "CAH10-01-04",  # aeronautical and aerospace
            "CAH10-01-05",  # naval architecture
            "CAH10-01-06",  # bioengineering, medical and biomedical
            "CAH10-01-07",  # civil
            "CAH10-01-08",  # electrical and electronic
            "CAH10-01-09",  # chemical, process and energy
            "CAH10-01-10",  # others in engineering
        ),
        family=STEM,
        focus=True,
        note=(
            "All ten engineering disciplines in CAH10-01. The CAH10-03 technology "
            "lines (materials, polymers and textiles, maritime technology, "
            "biotechnology) are not engineering degrees and are excluded."
        ),
    ),
    SubjectGroup(
        key="medicine",
        label="Medicine",
        level="cah3",
        codes=(
            "CAH01-01-02",  # medicine (non-specific)
            "CAH01-01-03",  # medicine by specialism
        ),
        family=HEALTH,
        focus=True,
        note=(
            "Medicine only. Excludes dentistry (CAH01-01-04) and medical sciences "
            "(CAH01-01-01), and contains no nursing, midwifery or allied health "
            "professions -- those sit in CAH02 and are reported separately."
        ),
    ),
    SubjectGroup(
        key="mathematical_sciences",
        label="Mathematical sciences",
        level="cah1",
        codes=("CAH09",),
        family=STEM,
        focus=True,
        note="Mathematics, statistics and operational research.",
    ),
    SubjectGroup(
        key="nursing_midwifery",
        label="Nursing and midwifery",
        level="cah3",
        codes=(
            "CAH02-04-01",  # nursing (non-specific)
            "CAH02-04-02",  # adult
            "CAH02-04-03",  # community
            "CAH02-04-04",  # midwifery
            "CAH02-04-05",  # children's
            "CAH02-04-06",  # dental nursing
            "CAH02-04-07",  # mental health
            "CAH02-04-08",  # learning disabilities
            "CAH02-04-09",  # others in nursing
        ),
        family=HEALTH,
        focus=False,
        note="The CAH02-04 nursing and midwifery lines, held apart from medicine.",
    ),
    SubjectGroup(
        key="allied_health",
        label="Health and care (allied)",
        level="cah1",
        codes=("CAH02",),
        family=HEALTH,
        focus=False,
        note=(
            "Whole of CAH02, subjects allied to medicine: pharmacy, nursing and "
            "midwifery, biomedical and healthcare science, physiotherapy, "
            "nutrition, occupational therapy and counselling."
        ),
    ),
    SubjectGroup(
        key="psychology",
        label="Psychology",
        level="cah1",
        codes=("CAH04",),
        family=SOCIAL,
        focus=False,
        note="Whole of CAH04.",
    ),
    SubjectGroup(
        key="business",
        label="Business and management",
        level="cah1",
        codes=("CAH17",),
        family=SOCIAL,
        focus=False,
        note="Whole of CAH17, including accounting, finance and marketing.",
    ),
    SubjectGroup(
        key="creative_arts",
        label="Creative arts and design",
        level="cah1",
        codes=("CAH25",),
        family=ARTS,
        focus=False,
        note="Whole of CAH25: art, design, music, drama, dance, film and photography.",
    ),
    SubjectGroup(
        key="biological_sciences",
        label="Biological and sport sciences",
        level="cah1",
        codes=("CAH03",),
        family=STEM,
        focus=False,
        note="Whole of CAH03.",
    ),
    SubjectGroup(
        key="social_sciences",
        label="Social sciences",
        level="cah1",
        codes=("CAH15",),
        family=SOCIAL,
        focus=False,
        note="Whole of CAH15: sociology, politics, economics, social policy.",
    ),
    SubjectGroup(
        key="law",
        label="Law",
        level="cah1",
        codes=("CAH16",),
        family=SOCIAL,
        focus=False,
        note="Whole of CAH16.",
    ),
    SubjectGroup(
        key="humanities",
        label="Humanities and languages",
        level="cah1",
        codes=("CAH19", "CAH20"),
        family=ARTS,
        focus=False,
        note="Language and area studies (CAH19) with history, philosophy and religion (CAH20).",
    ),
    SubjectGroup(
        key="education",
        label="Education and teaching",
        level="cah1",
        codes=("CAH22",),
        family=SOCIAL,
        focus=False,
        note="Whole of CAH22, including undergraduate teacher training.",
    ),
)

BY_KEY = {g.key: g for g in GROUPS}

# The disciplines the brief is actually about, in the order they are read.
FOCUS_KEYS = [g.key for g in GROUPS if g.focus]

# Everything the "vs the rest of the sector" comparisons put on screen.
COMPARATOR_KEYS = [
    "computing",
    "physical_sciences",
    "engineering",
    "medicine",
    "nursing_midwifery",
    "psychology",
    "business",
    "creative_arts",
]

# Detail lines carried through as their own series where the headline group
# hides something the brief asks about.
DETAIL_LINES: dict[str, tuple[str, str]] = {
    "CAH07-01-01": ("physics", "Physics"),
    "CAH07-02-01": ("chemistry", "Chemistry"),
    "CAH11-01-01": ("computer_science", "Computer science"),
    "CAH11-01-04": ("software_engineering", "Software engineering"),
    "CAH11-01-05": ("artificial_intelligence", "Artificial intelligence"),
    "CAH09-01-01": ("mathematics", "Mathematics"),
    "CAH02-04-04": ("midwifery", "Midwifery"),
}


def extract_code(label: str) -> str | None:
    """Pull ``CAH11-01-04`` out of ``(CAH11-01-04) software engineering``."""
    if not isinstance(label, str):
        return None
    match = CODE_RE.search(label)
    return match.group(1) if match else None


def assign_groups(frame: pd.DataFrame, cah1_col: str, cah3_col: str) -> pd.DataFrame:
    """Tag each UCAS row with the analysis group it belongs to.

    Rows that no group claims are dropped by the caller. A row can only ever
    belong to one group at a given level, but CAH1- and CAH3-level groups
    overlap by design (nursing sits inside allied health), so the two levels
    are resolved separately and stacked.
    """
    work = frame.copy()
    work["cah1_code"] = work[cah1_col].map(extract_code)
    work["cah3_code"] = work[cah3_col].map(extract_code)

    cah1_lookup: dict[str, str] = {}
    cah3_lookup: dict[str, str] = {}
    for group in GROUPS:
        target = cah1_lookup if group.level == "cah1" else cah3_lookup
        for code in group.codes:
            target[code] = group.key

    # CAH1 groups are read off the published subtotal row (CAH3 == "All") so we
    # inherit UCAS' own rounding rather than re-deriving it from components.
    is_subtotal = work[cah3_col].eq("All")
    from_cah1 = work[is_subtotal].copy()
    from_cah1["group_key"] = from_cah1["cah1_code"].map(cah1_lookup)

    from_cah3 = work[~is_subtotal].copy()
    from_cah3["group_key"] = from_cah3["cah3_code"].map(cah3_lookup)

    tagged = pd.concat([from_cah1, from_cah3], ignore_index=True)
    return tagged[tagged["group_key"].notna()]


def definitions_table() -> pd.DataFrame:
    """The taxonomy as a table, for publication alongside the numbers."""
    return pd.DataFrame(
        [
            {
                "group": g.label,
                "key": g.key,
                "family": g.family,
                "defined_at": "CAH1" if g.level == "cah1" else "CAH3",
                "codes": ", ".join(g.codes),
                "in_core_comparison": g.key in COMPARATOR_KEYS,
                "definition": g.note,
            }
            for g in GROUPS
        ]
    )
