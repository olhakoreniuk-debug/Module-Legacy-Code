import datetime

from dataclasses import dataclass
from typing import List

from data.connection import db_cursor
from data.users import User


@dataclass
class Rebloom:
    id: int
    sender: str
    content: str
    sent_timestamp: datetime.datetime
    rebloomed_by: str
    original_sent_timestamp: datetime.datetime
    rebloom_count: int


def add_rebloom(*, rebloomer: User, bloom_id: int) -> bool:
    with db_cursor() as cur:
        cur.execute(
            """
            INSERT INTO reblooms (
                bloom_id,
                rebloomer_id,
                rebloom_timestamp
            )
            VALUES (
                %(bloom_id)s,
                %(rebloomer_id)s,
                %(rebloom_timestamp)s
            )
            ON CONFLICT (bloom_id, rebloomer_id) DO NOTHING
            RETURNING id
            """,
            {
                "bloom_id": bloom_id,
                "rebloomer_id": rebloomer.id,
                "rebloom_timestamp": datetime.datetime.now(
                    datetime.UTC
                ),
            },
        )

        return cur.fetchone() is not None


def get_rebloom_count(bloom_id: int) -> int:
    with db_cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM reblooms
            WHERE bloom_id = %s
            """,
            (bloom_id,),
        )

        return cur.fetchone()[0]


def get_reblooms_for_user(username: str) -> List[Rebloom]:
    with db_cursor() as cur:
        cur.execute(
            """
            SELECT
                blooms.id,
                original_user.username,
                blooms.content,
                reblooms.rebloom_timestamp,
                rebloomer.username,
                blooms.send_timestamp,
                (
                    SELECT COUNT(*)
                    FROM reblooms AS count_reblooms
                    WHERE count_reblooms.bloom_id = blooms.id
                )
            FROM reblooms
            INNER JOIN blooms
                ON blooms.id = reblooms.bloom_id
            INNER JOIN users AS original_user
                ON original_user.id = blooms.sender_id
            INNER JOIN users AS rebloomer
                ON rebloomer.id = reblooms.rebloomer_id
            WHERE rebloomer.username = %s
            ORDER BY reblooms.rebloom_timestamp DESC
            """,
            (username,),
        )

        rows = cur.fetchall()

    return [
        Rebloom(
            id=bloom_id,
            sender=sender_username,
            content=content,
            sent_timestamp=rebloom_timestamp,
            rebloomed_by=rebloomer_username,
            original_sent_timestamp=original_timestamp,
            rebloom_count=rebloom_count,
        )
        for (
            bloom_id,
            sender_username,
            content,
            rebloom_timestamp,
            rebloomer_username,
            original_timestamp,
            rebloom_count,
        ) in rows
    ]
