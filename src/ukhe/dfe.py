"""Teacher supply panels from DfE Explore Education Statistics.

Three questions, three files:

* how many people started training in a subject, against the target -- ITT census
* how many posts were advertised and unfilled -- school workforce vacancies
* who is actually in front of the class -- subject taught by highest qualification

All three are England-only. The UCAS panels are UK-wide, so the dashboard keeps
them on separate charts rather than dividing one by the other.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import RAW

ITT_DIR = RAW / "extracted" / "dfe_itt_census"
SWF_DIR = RAW / "extracted" / "dfe_school_workforce"

ITT_TIMESERIES = "table2_amended.csv"
VACANCIES = "vacancies_secondary_classroom_teachers_subjects_nat_2010_2025.csv"
SUBJECTS_TAUGHT = "workforce_secondary_specialist_subjects_taught_2010_2025.csv"

# The shortage subjects the brief names, plus the two comparators that make the
# scale of the gap legible.
SHORTAGE_SUBJECTS = ["Physics", "Chemistry", "Mathematics", "Computing"]
CONTEXT_SUBJECTS = ["Biology", "English", "Geography", "History"]

# DfE names the computing subject differently in each collection.
ITT_TO_WORKFORCE = {
    "Computing": "Computer Science",
    "Physics": "Physics",
    "Chemistry": "Chemistry",
    "Mathematics": "Mathematics",
    "Biology": "Biology",
    "English": "English",
    "Geography": "Geography",
    "History": "History",
}

# Where a teaching subject lines up with a UCAS analysis group, so the two
# halves of the dashboard can be read against each other.
SUBJECT_TO_UCAS_GROUP = {
    "Physics": "physical_sciences",
    "Chemistry": "physical_sciences",
    "Mathematics": "mathematical_sciences",
    "Computing": "computing",
    "Biology": "biological_sciences",
}


def _path(directory: Path, name: str) -> Path:
    path = directory / name
    if not path.exists():
        raise FileNotFoundError(
            f"{name} not found. Run `python scripts/fetch_data.py` first."
        )
    return path


def academic_year_start(period: str) -> int:
    """``202122`` -> ``2021``."""
    return int(str(period)[:4])


def itt_recruitment() -> pd.DataFrame:
    """Postgraduate ITT entrants against the recruitment target, by subject.

    The headline series is the ``Original`` inclusion status -- the trainees who
    have always been counted, on both sides of the ratio. That is DfE's own
    published measure, but it carries a discontinuity worth knowing about: up to
    2024/25 self-funded trainees sat outside both the entrant count and the
    target, and from 2025/26 they sit inside both. Those trainees are carried
    here as ``self_funded_entrants`` (the ``Previously excluded`` rows, which
    exist for 2019/20 to 2024/25 only) so the size of the change is visible
    rather than buried.

    Targets move too, and by more than most readers expect -- the physics target
    ran from 1,265 in 2019/20 to 2,530 in 2021/22 and back to 1,410 in 2025/26.
    Percentage of target is therefore never plotted without the levels beside it.
    """
    frame = pd.read_csv(_path(ITT_DIR, ITT_TIMESERIES), dtype=str)
    headline = frame[frame["inclusion_status"].eq("Original")]

    entrants = headline[
        headline["breakdown_topic"].eq("Entrants")
        & headline["breakdown"].eq("Postgraduates")
    ][["time_period", "itt_subject", "trainee_number"]].rename(
        columns={"trainee_number": "postgraduate_entrants"}
    )

    targets = headline[
        headline["breakdown_topic"].eq("Target")
        & headline["breakdown"].eq("ITT Recruitment")
    ][["time_period", "itt_subject", "trainee_number", "trainee_percentage"]].rename(
        columns={"trainee_number": "target", "trainee_percentage": "pct_of_target"}
    )

    self_funded = frame[
        frame["inclusion_status"].eq("Previously excluded")
        & frame["breakdown_topic"].eq("Entrants")
        & frame["breakdown"].eq("Postgraduates")
    ][["time_period", "itt_subject", "trainee_number"]].rename(
        columns={"trainee_number": "self_funded_entrants"}
    )

    panel = entrants.merge(targets, on=["time_period", "itt_subject"], how="inner")
    panel = panel.merge(self_funded, on=["time_period", "itt_subject"], how="left")
    panel["academic_year_start"] = panel["time_period"].map(academic_year_start)
    panel["academic_year"] = panel["time_period"].map(
        lambda p: f"{p[:4]}/{p[4:]}"
    )
    for column in ("postgraduate_entrants", "target", "pct_of_target",
                   "self_funded_entrants"):
        panel[column] = pd.to_numeric(panel[column], errors="coerce")

    # From 2025/26 self-funded trainees are already inside the headline count.
    panel["self_funded_in_headline"] = panel["academic_year_start"] >= 2025
    panel["shortfall"] = panel["target"] - panel["postgraduate_entrants"]
    panel["is_shortage_subject"] = panel["itt_subject"].isin(SHORTAGE_SUBJECTS)
    panel["ucas_group_key"] = panel["itt_subject"].map(SUBJECT_TO_UCAS_GROUP)

    panel = panel.rename(columns={"itt_subject": "subject"})
    return panel.sort_values(
        ["subject", "academic_year_start"], ignore_index=True
    ).drop(columns="time_period")


def secondary_vacancies() -> pd.DataFrame:
    """Vacant secondary classroom teacher posts by subject, England."""
    frame = pd.read_csv(_path(SWF_DIR, VACANCIES), dtype=str)
    frame = frame.rename(columns={"vacancy_subject": "subject"})
    frame["academic_year_start"] = frame["time_period"].map(academic_year_start)
    frame["academic_year"] = frame["time_period"].map(lambda p: f"{p[:4]}/{p[4:]}")
    for column in ("vacancies", "vacancy_rate"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame["ucas_group_key"] = frame["subject"].map(
        {v: SUBJECT_TO_UCAS_GROUP.get(k) for k, v in ITT_TO_WORKFORCE.items()}
    )
    keep = ["academic_year", "academic_year_start", "subject", "vacancies",
            "vacancy_rate", "ucas_group_key"]
    return frame[keep].sort_values(
        ["subject", "academic_year_start"], ignore_index=True
    )


def out_of_field_teaching() -> pd.DataFrame:
    """Share of teaching hours delivered without a relevant post-A-level qualification.

    Reported for years 7-13. This is the measure that shows what a recruitment
    shortfall turns into once it reaches a timetable: the lessons still happen,
    they are just covered by someone whose own subject is something else.

    DfE only crosses subject taught by qualification for qualified teachers --
    the ``Total`` and ``Non-qualified teacher`` rows exist but carry a single
    "Any including none" qualification level, so the denominator here is
    qualified classroom teachers rather than all of them.
    """
    frame = pd.read_csv(_path(SWF_DIR, SUBJECTS_TAUGHT), dtype=str)
    frame = frame[
        frame["year_group"].eq("7 to 13")
        & frame["qualified_status"].eq("Qualified teacher")
        & frame["highest_subject_qualification"].eq("No relevant post A level qualification")
    ]
    frame = frame.rename(columns={"subject": "subject"})
    frame["academic_year_start"] = frame["time_period"].map(academic_year_start)
    frame["academic_year"] = frame["time_period"].map(lambda p: f"{p[:4]}/{p[4:]}")
    for column in ("headcount", "hours", "hours_percentage", "headcount_percentage"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    frame = frame.rename(columns={"hours_percentage": "pct_hours_out_of_field"})
    keep = ["academic_year", "academic_year_start", "subject",
            "pct_hours_out_of_field", "hours", "headcount"]
    return frame[keep].dropna(subset=["pct_hours_out_of_field"]).sort_values(
        ["subject", "academic_year_start"], ignore_index=True
    )
