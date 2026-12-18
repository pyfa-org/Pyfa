import sys

import pytest


@pytest.mark.parametrize(
    ("name", "expected_id"),
    [
        ("Gas Cloud Harvester I", 60313),
        ("Gas Cloud Harvester II", 60314),
        ("'Crop' Gas Cloud Harvester", 25540),
    ],
)
def test_gas_cloud_module_name_lookup(monkeypatch, name, expected_id):
    monkeypatch.setattr(sys, "_called_from_test", True, raising=False)
    from service.market import Market

    assert Market.getItem(name).ID == expected_id
