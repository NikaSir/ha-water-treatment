"""Actual maintenance instants must be explicit, durable and ordered."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import unittest
from test_filter_store import load_adapter
from types import SimpleNamespace
from copy import deepcopy


class MaintenanceTimeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.adapter, self.store = load_adapter()
        self.now = datetime(2026, 10, 12, 14, 35, 29, tzinfo=ZoneInfo('Europe/Moscow'))
        self.adapter.dt_util.now = lambda: self.now
        self.hass = SimpleNamespace(states=SimpleNamespace(get=lambda _: None), data={})
        self.manager = self.adapter.FilterStore(self.hass)
        await self.manager.load()

    async def write(self, action, payload, op=None):
        return await self.manager.mutate(action, payload, self.manager.revision, op)

    async def test_persistence_and_legacy_no_invented_time(self):
        await self.write('salt_check', {'date':'2026-10-11','level':'low'})
        await self.write('salt_topup', {'kg':5}, 'topup')
        await self.write('salt_check', {'date':'2026-10-12','level':'enough','performed_now':True})
        await self.write('record', {'filter':'softening','date':'2026-10-10','time':'12:15'})
        await self.write('replace', {'filter':'postcarbon'})
        await self.write('treatment_gh', {'point':'mains','drops':16,'date':'2026-10-11'})
        await self.write('treatment_gh', {'point':'softener','drops':4,'date':'2026-10-12','time':'12:05'})
        await self.write('salt_service', {'date':'2026-10-12','time':'10:00','remaining_kg':5,'added_kg':0})
        await self.write('salt_regeneration', {'date':'2026-10-12','time':'11:00','completed':True,'salt_kg':1})
        await self.write('salt_remove', {'date':'2026-10-12','time':'12:00','kg':1})
        await self.write('treatment_settings', {'resin_replaced':'2026-10-11','resin_time':'08:30'})
        data = self.manager.data
        self.assertNotIn('performed_at', data['salt']['history'][0])
        self.assertEqual(data['salt']['history'][1]['performed_at'], self.now.isoformat())
        self.assertEqual(data['cartridges']['softening']['performed_at'], '2026-10-10T12:15:00+03:00')
        self.assertEqual(data['cartridges']['postcarbon']['performed_at'], self.now.isoformat())
        self.assertNotIn('performed_at', data['treatment']['gh_history'][0])
        self.assertEqual(data['treatment']['gh_history'][1]['performed_at'], '2026-10-12T12:05:00+03:00')
        self.assertEqual(data['salt']['history'][-1]['performed_at'], '2026-10-12T12:00:00+03:00')
        self.assertEqual(data['treatment']['resin_performed_at'], '2026-10-11T08:30:00+03:00')
        saved = deepcopy(self.store.saved)
        self.now = self.now.replace(hour=15)
        await self.manager.mutate('salt_topup', {'kg':5}, 1, 'topup')
        self.assertEqual(self.store.saved, saved)
        reloaded = self.adapter.FilterStore(self.hass)
        await reloaded.load()
        self.assertEqual(reloaded.data, data)

    async def test_check_order_and_future_rejected(self):
        await self.write('salt_check', {'level':'low','date':'2026-10-12','time':'10:00'})
        await self.write('salt_topup', {'kg':5,'date':'2026-10-12','time':'10:30'})
        self.assertEqual(self.manager.envelope['notifications']['observations']['softener']['state'], 'active')
        await self.write('salt_check', {'level':'enough','date':'2026-10-12','time':'11:00'})
        observation = self.manager.envelope['notifications']['observations']['softener']
        self.assertEqual(observation['state'], 'inactive')
        self.assertEqual(observation['resolution']['kind'], 'salt_checked')
        proof = self.manager.envelope['notifications']['evidence']['softener']
        self.assertEqual(proof['performed_at'], '2026-10-12T11:00:00+03:00')
        self.assertEqual(proof['prior_low']['performed_at'], '2026-10-12T10:00:00+03:00')
        before = deepcopy(self.store.saved)
        for time in ('15:00','99:00','bad'):
            with self.assertRaises(ValueError):
                await self.write('salt_check', {'level':'enough','date':'2026-10-12','time':time})
        self.assertEqual(self.store.saved, before)

    def test_dst_nonexistent_and_ambiguous_time(self):
        now = datetime(2026, 12, 1, tzinfo=ZoneInfo('Europe/Warsaw'))
        for stamp in ('2026-03-29','2026-10-25'):
            with self.assertRaises(ValueError):
                self.adapter.maintenance_instant({'time':'02:30'}, stamp, now)
