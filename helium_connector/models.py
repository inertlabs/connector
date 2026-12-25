from datetime import date, time
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from helium_connector.platform_constants import MAX_CYCLE_LENGTH, MAX_GRADE_SCALE_BANDS, MIN_CYCLE_LENGTH, \
    MIN_GRADE_SCALE_BANDS, GradeScalePreset, ResourceStatus
from helium_connector.settings import MAX_ASSIGNMENTS, MAX_EVENTS

Weekday = Literal["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"]
Title = Annotated[str, Field(min_length=1)]

WEEKDAYS: tuple[Weekday, ...] = ("sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday")


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, validate_by_name=True,
                              validate_by_alias=True, serialize_by_alias=True)


class Meeting(_Input):
    """
    When a class meets each week.
    """

    days: list[Weekday] = Field(min_length=1, max_length=7,
                                description="The weekdays the class meets at these times.")
    start_time: time = Field(description="Local start time.")
    end_time: time = Field(description="Local end time.")


class CycleSlot(_Input):
    """
    When a class meets on some days of a day cycle.
    """

    cycle_days: list[int] = Field(min_length=1, max_length=MAX_CYCLE_LENGTH,
                                  description="The cycle days the class meets at these times, counting from 1 (on "
                                              "an A/B Day cycle, 1 is A and 2 is B).")
    start_time: time = Field(description="Local start time.")
    end_time: time = Field(description="Local end time.")


class _Schedule(_Input):
    start_date: date | None = Field(default=None,
                                    description="The schedule's first day, if it starts after the class does.")
    end_date: date | None = Field(default=None,
                                  description="The schedule's last day, if it ends before the class does.")


class WeeklySchedule(_Schedule):
    """
    A class that meets on the same days every week.
    """

    pattern: Literal["weekly"]
    meetings: list[Meeting] = Field(min_length=1, max_length=20)


class WeekRotationSchedule(_Schedule):
    """
    A class that meets every other week (Week A/B, odd/even, or fortnightly weeks).
    """

    pattern: Literal["week_rotation"]
    week: Literal["A", "B"] = Field(description="The week of the rotation this schedule meets.")
    week_a_starts_on: date = Field(description="A date in a Week A; the rotation alternates from that week.")
    meetings: list[Meeting] = Field(min_length=1, max_length=20)


class DayCycleSchedule(_Schedule):
    """
    A class on a rotating cycle of school days: A/B Day, or a numbered cycle (Day 1, Day 2, and so on).
    """

    pattern: Literal["day_cycle"]
    cycle_length: int = Field(ge=MIN_CYCLE_LENGTH, le=MAX_CYCLE_LENGTH,
                              description="School days in one cycle (2 for A/B Day). The cycle advances one day per "
                                          "school day, Monday to Friday, skipping the term's no-class dates.")
    day_one: date = Field(description="A school day within the class's dates that is cycle Day 1 (an A Day, on an "
                                      "A/B Day cycle). The cycle counts school days from it.")
    slots: list[CycleSlot] = Field(min_length=1, max_length=MAX_CYCLE_LENGTH)


Schedule = Annotated[WeeklySchedule | WeekRotationSchedule | DayCycleSchedule, Field(discriminator="pattern")]


class GradeBand(_Input):
    """
    One band of a grade scale: a class grade at or above `min_grade` earns `grade_point`.
    """

    min_grade: Decimal = Field(description="The lowest class grade percentage in the band.")
    grade_point: Decimal = Field(description="The grade point the band earns.")
    label: str | None = Field(default=None, description="The band's letter or name, e.g. `A-` or `2:1`.")


GradeBands = Annotated[list[GradeBand], Field(min_length=MIN_GRADE_SCALE_BANDS, max_length=MAX_GRADE_SCALE_BANDS)]
GradeScale = GradeScalePreset | GradeBands


class Category(_Input):
    """
    A grading category, as the syllabus weighs it. A class is graded either by weighted categories or by points.
    """

    title: Title
    weight: Decimal = Field(default=Decimal(0),
                            description="Percent of the class grade. 0 for every category means points-based "
                                        "grading.")


class Homework(_Input):
    """
    One graded item: homework, a quiz, an exam, a project. Recurring work due on a pattern ("a problem set every
    Friday") is one assignment with a `recurrence_rule`. Work the syllabus lists on specific dates is one assignment
    per date.
    """

    model_config = ConfigDict(title="Assignment")

    title: Title
    category: str | None = Field(default=None,
                                 description="The title of one of this class's categories. Unset puts it in "
                                             "Uncategorized.")
    points: Decimal | None = Field(default=None,
                                   description="What it's worth in a points-based class, such as 150; each "
                                               "occurrence, if it repeats. Unset counts as 100 until it's graded.")
    due_date: date = Field(description="Local due date (an exam's date); the first occurrence, if it repeats.")
    due_time: time | None = Field(default=None,
                                  description="Local due time (an exam's start). Work due in class is due when the "
                                              "class starts that day. Unset makes it an all-day item.")
    end_time: time | None = Field(default=None, description="Local end time, for items that span time (exams).")
    recurrence_rule: str | None = Field(
        default=None,
        description="iCal RRULE repeating the assignment from its `due_date`, e.g. "
                    "`FREQ=WEEKLY;BYDAY=FR;UNTIL=20261211` (`UNTIL` is a local date). Occurrences on the term's or "
                    "the class's no-class dates are skipped. preview_import_term reports a rule Helium doesn't "
                    "accept.")
    resources: list[str] = Field(default_factory=list, max_length=50,
                                 description="The titles of this class's resources the assignment uses (a reading's "
                                             "textbook, the site it's turned in on).")


class Resource(_Input):
    """
    Something a class uses: a textbook, software, a supply, or a link (the school's learning platform, a publisher's
    homework site). A resource several classes use is listed in each, the same way.
    """

    title: Title
    group: Title = Field(description="The resource group it goes in, such as Textbooks, Supplies, or Links. A group "
                                     "the student already has with this name is reused.")
    website: str | None = Field(default=None, description="A full URL.")
    status: ResourceStatus = Field(default="Needed",
                                   description="Digital for a website or login, Owned for what the student already "
                                               "has.")


class Course(_Input):
    """
    One class, from its syllabus. A lecture and its lab, recitation, or discussion graded together are one class with
    a schedule each; graded separately, they're separate classes.
    """

    model_config = ConfigDict(title="Class")

    title: Title
    credits: Decimal | None = Field(default=None,
                                    description="Credit hours. Syllabi often leave these out, though the student "
                                                "knows them. Unset imports as 0.")
    grade_scale: GradeScale | None = Field(
        default=None,
        description="The class's own grade scale (a preset's name, or its bands when no preset matches it), only "
                    "when its syllabus grades differently from the term's (whole letters in a term graded with +/-, "
                    "say). preview_import_term reports one Helium doesn't accept for a new term; in a term already in "
                    "Helium, one that doesn't fit uses the term's. Unset uses the term's.")
    room: str | None = Field(default=None, description="Where the class meets in person.")
    is_online: bool = Field(default=False, description="The class meets online, with no room.")
    teacher_name: str | None = None
    teacher_email: str | None = None
    website: str | None = None
    start_date: date | None = Field(default=None, description="The class's first day, if not the term's.")
    end_date: date | None = Field(default=None, description="The class's last day, if not the term's.")
    no_class_dates: list[date] = Field(default_factory=list, max_length=366,
                                       description="Days this class doesn't meet, beyond the term's.")
    schedules: list[Schedule] = Field(default_factory=list, max_length=20,
                                      description="When the class meets. A class can have several (a lecture and a "
                                                  "lab).")
    categories: list[Category] = Field(default_factory=list, max_length=50)
    homework: list[Homework] = Field(default_factory=list, max_length=MAX_ASSIGNMENTS, alias="assignments")
    resources: list[Resource] = Field(default_factory=list, max_length=50)


class Event(_Input):
    """
    An ungraded calendar item (office hours, a review session).
    """

    title: Title
    start_date: date = Field(description="Local date of the event; the first occurrence, if it repeats.")
    start_time: time | None = Field(default=None, description="Local start time. Unset makes it all-day.")
    end_time: time | None = Field(default=None, description="Local end time.")
    recurrence_rule: str | None = Field(
        default=None,
        description="iCal RRULE repeating the event from its `start_date`, e.g. "
                    "`FREQ=WEEKLY;BYDAY=TU,TH;UNTIL=20261211` (`UNTIL` is a local date). Occurrences on the term's "
                    "no-class dates are skipped. preview_import_term reports a rule Helium doesn't accept.")


class CourseGroup(_Input):
    """
    The term the classes belong to. One term holds every class the student takes in it.
    """

    model_config = ConfigDict(title="Term")

    title: Title
    start_date: date
    end_date: date
    no_class_dates: list[date] = Field(default_factory=list, max_length=366,
                                       description="Days no class meets (holidays, breaks).")
    grade_scale: GradeScale | None = Field(
        default=None,
        description="The school's grade scale, which turns class grades into grade points for GPA: a preset's name, "
                    "or the scale's bands when no preset matches it. Unset copies the student's most recent term's, "
                    "or none (no GPA) for their first term.")


class TermPlan(_Input):
    """
    A plan whose term is known: a new one, or one already in Helium as Helium has it. Dates and times are local: Helium
    places them in the time zone set in the student's Helium account.
    """

    course_group: CourseGroup = Field(alias="term")
    courses: list[Course] = Field(min_length=1, max_length=50, alias="classes")
    events: list[Event] = Field(default_factory=list, max_length=MAX_EVENTS)


class ExistingTerm(_Input):
    """
    A term already in Helium, for classes that come after it was imported.
    """

    model_config = ConfigDict(title="Existing term")

    id: int = Field(description="The term's id, from list_classes.")


class ImportPlan(_Input):
    """
    A term's assignments, events, classes, schedules, and grading, read from the syllabi of every class in the term,
    for a new term or one already in Helium. Dates and times are local: Helium places them in the time zone set in the
    student's Helium account.
    """

    course_group: CourseGroup | ExistingTerm = Field(alias="term")
    courses: list[Course] = Field(min_length=1, max_length=50, alias="classes")
    events: list[Event] = Field(default_factory=list, max_length=MAX_EVENTS)
