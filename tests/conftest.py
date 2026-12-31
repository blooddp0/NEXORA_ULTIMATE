import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from app import create_app


@pytest.fixture
def app():
    application = create_app({"TESTING": True, "DATABASE": ":memory:"})
    with application.app_context():
        yield application


@pytest.fixture
def client(app):
    return app.test_client()
