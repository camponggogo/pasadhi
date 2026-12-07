import json
from pathlib import Path
import shutil
import subprocess
import pytest
from pasadhi.app import work_fleet, work_gui, work_groups


def test_saved_group_inventory_is_local_and_excludes_credentials(tmp_path, monkeypatch):
    groups = tmp_path / 'pqc-groups'
    groups.mkdir()
    (groups/'ccc.json').write_text(json.dumps({'mode':'lan-group','host':'192.168.1.47','port':9443,
        'label':'Office CCC','coordinator':{'id':'coordinator:office','private_secret':'do-not-return'},
        'key':'private-key-data','token':'private-token-data'}))
    (groups/'abcd.json').write_text('{broken')
    (groups/'wapakpetch.json').write_text(json.dumps({'mode':'lan-group','host':'192.168.1.60','port':None}))
    def no_network(*args, **kwargs):raise AssertionError('Inventory must not query coordinators')
    monkeypatch.setattr(work_fleet, 'query', no_network)
    data = work_fleet.profile_summaries(tmp_path)
    assert {item['id'] for item in data} == {'ccc','abcd','wapakpetch'}
    ccc = next(item for item in data if item['id']=='ccc')
    assert ccc['host']=='192.168.1.47' and ccc['port']==9443 and ccc['saved']
    assert ccc['coordinator']=='coordinator:office'
    assert 'private-' not in json.dumps(data) and 'private_secret' not in json.dumps(data)
    assert next(item for item in data if item['id']=='wapakpetch')['port']==9443


def test_group_inventory_remains_available_when_active_coordinator_times_out(tmp_path, monkeypatch):
    import threading
    from urllib.request import Request, urlopen
    from urllib.error import HTTPError
    monkeypatch.setattr(work_gui.identity, 'config_dir', lambda: tmp_path)
    groups=tmp_path/'pqc-groups';groups.mkdir()
    (groups/'ccc.json').write_text(json.dumps({'mode':'lan-group','host':'192.168.1.47','port':9443,'local_host':False}))
    state=work_gui.Workspace(tmp_path/'storage')
    state.write_config({'work_fleet_group':'ccc'})
    def timeout(*args, **kwargs):raise ValueError('Coordinator connection timed out')
    monkeypatch.setattr(state, 'fleet_view', timeout)
    server=work_gui.WorkServer(state);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    headers={'Origin':server.origin,'X-Pasadhi-Session':server.token}
    try:
        with pytest.raises(HTTPError):urlopen(Request(server.origin+'/api/fleet',headers=headers),timeout=3)
        with urlopen(Request(server.origin+'/api/fleet-groups',headers=headers),timeout=3) as response:data=json.load(response)
        assert data['groups']==['ccc']
        assert data['profiles'][0]['host']=='192.168.1.47'
        assert data['profiles'][0]['saved'] is True
    finally:server.shutdown();server.server_close();thread.join()


def test_ui_keeps_saved_cards_after_empty_discovery_and_timeout():
    node=shutil.which('node')
    if not node:pytest.skip('Node required for the UI state regression')
    source=(Path(__file__).parent/'work_ui/work.js').read_text(encoding='utf-8')
    renderer=source[source.index('function fleetGroupKey('):source.index('async function changeGroup(')]
    fixture=[{'id':'ccc','host':'192.168.1.47','port':9443}, {'id':'abcd','host':'192.168.1.20','port':9443}]
    harness="""
const assert=require('node:assert/strict');
class Element {
 constructor(){this.children=[];this.textContent='';}
 append(...items){this.children.push(...items)}
 replaceChildren(...items){this.children=items}
}
const elements=new Map();
const $=id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id)};
const document={createElement:()=>new Element()};
const handle=fn=>fn;
let configuredFleetGroups=FIXTURE, discoveredLanGroups=[], broadcastingFleetGroups=[], activeFleetGroup='ccc', fleetConnectionError='';
""".replace('FIXTURE',json.dumps(fixture))
    checks="""
renderLanGroups([]);
assert.equal($('lan-groups').children.length,2);
fleetConnectionError='timed out';renderLanGroups([]);
const text=element=>[element.textContent,...element.children.map(text)].join(' ');
assert.match(text($('lan-groups')),/ccc/);
assert.match(text($('lan-groups')),/Coordinator/);
assert.match(text($('lan-groups')),/abcd/);
renderLanGroups([{id:'ccc',host:'192.168.1.47',port:9443}]);
assert.equal($('lan-groups').children.length,2);
// Separate advertised endpoints with the same group ID must not hide each other.
renderLanGroups([{id:'ccc',host:'192.168.1.48',port:9443}]);
assert.equal($('lan-groups').children.length,3);
renderLanGroups([]);
assert.equal($('lan-groups').children.length,2);
configuredFleetGroups=[];renderLanGroups([]);
assert.match(text($('lan-groups')),/Group/);
console.log('UI group inventory: PASS');
"""
    result=subprocess.run([node],input=harness+renderer+checks,text=True,capture_output=True,timeout=10)
    assert result.returncode==0,result.stdout+result.stderr
