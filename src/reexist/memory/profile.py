"""Local developer opportunity preferences."""

from pydantic import Field

from reexist.memory.database import SQLiteDatabase
from reexist.models import ReexistBaseModel


class DeveloperProfile(ReexistBaseModel):
    languages: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)
    experience: str | None = Field(default=None, max_length=300)
    learning_objectives: list[str] = Field(default_factory=list)
    hours_per_week: int | None = Field(default=None, ge=0, le=168)
    team_size: int | None = Field(default=None, ge=1, le=100)
    budget: str | None = Field(default=None, max_length=120)
    complexity: str | None = Field(default=None, max_length=120)
    licenses: list[str] = Field(default_factory=list)
    excluded_domains: list[str] = Field(default_factory=list)
    excluded_opportunities: list[str] = Field(default_factory=list)


def get_profile(db: SQLiteDatabase) -> DeveloperProfile:
    row = (
        db.connect()
        .execute("SELECT profile_json FROM developer_profile WHERE profile_id = 1")
        .fetchone()
    )
    return DeveloperProfile.model_validate_json(row["profile_json"]) if row else DeveloperProfile()


def update_profile(db: SQLiteDatabase, changes: dict[str, object]) -> DeveloperProfile:
    with db.transaction() as connection:
        connection.execute("BEGIN IMMEDIATE")
        profile = DeveloperProfile.model_validate({**get_profile(db).model_dump(), **changes})
        connection.execute(
            """
            INSERT INTO developer_profile (profile_id, profile_json) VALUES (1, ?)
            ON CONFLICT(profile_id) DO UPDATE SET profile_json = excluded.profile_json
            """,
            (profile.model_dump_json(),),
        )
    return profile
