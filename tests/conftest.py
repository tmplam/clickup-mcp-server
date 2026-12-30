import pytest

from clickup_mcp.catalog import Catalog


@pytest.fixture(scope="session")
def catalog():
    return Catalog()
