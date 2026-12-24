"""Daat 0.5.1 readiness alignment and campaign compatibility."""
import copy
import unittest
from pathlib import Path
from levels.bridge_checks import readiness_matches
from levelupdiag_core.cli import parser
from levelupdiag_core.manifest import load_manifest, resolve_selection

class DaatAlignment(unittest.TestCase):
    def test_default_and_complete_local_campaign(self):
        self.assertEqual(parser().parse_args(['run']).selection,'pont-local')
        manifest=load_manifest(Path(__file__).resolve().parents[1])
        local={x['id'] for x in resolve_selection(manifest,'complet-local')}
        full={x['id'] for x in resolve_selection(manifest,'complet')}
        self.assertEqual(local,full-{'B26'})
        self.assertIn('D14',local)
        self.assertIn('B26',full)

    def test_readiness_rejects_scope_or_version_drift(self):
        data={'schema':'daat.information-bridge-readiness/1.0-local',
              'product_name':'Daat','product_version':'0.5.1',
              'result':'NOT_PRODUCTION_QUALIFIED',
              'deployment_declaration':{'as_of':'2026-12-12','source':'maintainer_declaration',
                    'active_connections_declared':0,'observed':False,'scope':'local_offline_manual'},
              'connection_observation':{'method':'none','active_connections':None,
                    'live_connectivity_verified':False,'catalog_entries_are_connections':False},
              'registry':{'profiles':89,'families':36},
              'components':{'manual_chatgpt':'implemented_no_api_transfer','kristal_authoring':'out_of_scope'}}
        self.assertTrue(readiness_matches(data,'0.5.1'))
        self.assertFalse(readiness_matches(data,'0.5.0'))
        for section,key,value in [('connection_observation','active_connections',0),
                                  ('connection_observation','live_connectivity_verified',True),
                                  ('deployment_declaration','active_connections_declared',1),
                                  ('registry','profiles',90),
                                  ('components','kristal_authoring','enabled')]:
            altered=copy.deepcopy(data);altered[section][key]=value
            self.assertFalse(readiness_matches(altered,'0.5.1'))
