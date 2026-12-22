"""zynthian_lv2.get_plugin_ports(): control ports and patch properties of an LV2 plugin, read through lilv."""

import pytest

from tests.bootstrap import STUBBED_MODULES

pytestmark = [pytest.mark.integration,
              pytest.mark.skipif("lilv" in STUBBED_MODULES, reason="python3-lilv not installed (stubbed)")]

PLUGIN_URI = "urn:zyntest:params"

# Its TTL only: lilv doesn't need the binary to list ports and properties
MANIFEST = """\
@prefix lv2:   <http://lv2plug.in/ns/lv2core#> .
@prefix rdfs:  <http://www.w3.org/2000/01/rdf-schema#> .
@prefix doap:  <http://usefulinc.com/ns/doap#> .
@prefix atom:  <http://lv2plug.in/ns/ext/atom#> .
@prefix patch: <http://lv2plug.in/ns/ext/patch#> .

<urn:zyntest:params#depth> a lv2:Parameter ; rdfs:label "Depth" ; rdfs:range atom:Float ;
    lv2:default 0.5 ; lv2:minimum 0.0 ; lv2:maximum 1.0 .
<urn:zyntest:params#sample> a lv2:Parameter ; rdfs:label "Sample" ; rdfs:range atom:Path .

<urn:zyntest:params> a lv2:Plugin ; lv2:binary <plugin.so> ; doap:name "Params" ;
    patch:writable <urn:zyntest:params#depth> , <urn:zyntest:params#sample> ;
    lv2:port [ a lv2:InputPort , lv2:ControlPort ; lv2:index 0 ; lv2:symbol "gain" ; lv2:name "Gain" ;
               lv2:default 1.0 ; lv2:minimum 0.0 ; lv2:maximum 2.0 ] .
"""


@pytest.fixture
def ports(tmp_path, monkeypatch):
    """Ports info of the test plugin, by name"""
    from zyngine import zynthian_lv2 as z

    bundle = tmp_path / "params.lv2"
    bundle.mkdir()
    (bundle / "manifest.ttl").write_text(MANIFEST)
    monkeypatch.setenv("LV2_PATH", str(tmp_path))
    z.init_lilv()
    yield {info["name"]: info for info in z.get_plugin_ports(PLUGIN_URI)}
    monkeypatch.undo()
    z.init_lilv()


def test_ports_and_properties_are_listed(ports):
    assert set(ports) == {"Gain", "Depth", "Sample"}
    assert ports["Depth"]["range"] == {"default": 0.5, "min": 0.0, "max": 1.0}
    assert ports["Sample"]["is_path"]


def test_a_patch_property_has_its_uri_and_a_port_has_none(ports):
    assert ports["Depth"]["uri"] == "urn:zyntest:params#depth"
    assert ports["Sample"]["uri"] == "urn:zyntest:params#sample"
    assert "uri" not in ports["Gain"]
