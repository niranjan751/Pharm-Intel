import os
import tempfile
import unittest
from unittest.mock import patch

from app.utils import schedule_loader


class FakeResult:
    def __init__(self, rows):
        self._rows = rows

    def scalars(self):
        return self

    def all(self):
        return self._rows


class FakeSession:
    def __init__(self):
        self.added = []
        self.committed = False

    async def execute(self, statement):
        return FakeResult([])

    def add(self, obj):
        self.added.append(obj)

    async def commit(self):
        self.committed = True


class ScheduleLoaderTests(unittest.IsolatedAsyncioTestCase):
    async def test_load_schedule_drugs_uses_supplied_session(self):
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", delete=False) as handle:
            handle.write("name,generic_name,schedule\nParacetamol,,H\n")
            csv_path = handle.name

        try:
            with patch.object(schedule_loader, "SCHEDULE_CSV", csv_path):
                session = FakeSession()
                inserted = await schedule_loader.load_schedule_drugs(session=session)

            self.assertEqual(inserted, 1)
            self.assertEqual(len(session.added), 1)
            self.assertTrue(session.committed)
        finally:
            os.remove(csv_path)


if __name__ == "__main__":
    unittest.main()
