class MockCRM:
    name = "mock"

    def __init__(self):
        self.upserts: list[dict] = []

    def write(self, object_name: str, primary_key: str, rows: list[dict]) -> dict:
        self.upserts.extend(rows)
        return {"object": object_name, "upserted": len(rows)}
