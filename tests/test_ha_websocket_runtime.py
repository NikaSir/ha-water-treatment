"""Smoke the schema as executed by an installed Home Assistant runtime."""
import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec('homeassistant'), 'Home Assistant runtime not installed')
class ActualHomeAssistantWebSocketTests(unittest.TestCase):
    def test_schema_defaults_and_invalid_message_use_runtime_exception(self):
        # Import HA first so its runtime can install its voluptuous compatibility alias.
        import homeassistant  # noqa: F401
        import probatio
        from custom_components.water_treatment.filters import filters_command
        schema = filters_command._ws_schema
        result = schema({'id': 1, 'type': 'water_treatment/filters'})
        self.assertEqual(result['action'], 'get')
        self.assertEqual(result['payload'], {})
        with self.assertRaises(probatio.Invalid):
            schema({'id': 2, 'type': 'water_treatment/filters', 'action': 'invalid'})


@unittest.skipUnless(importlib.util.find_spec('homeassistant'), 'Home Assistant runtime not installed')
class ActualHomeAssistantSetupTests(unittest.IsolatedAsyncioTestCase):
    async def test_setup_verifies_loaded_build_and_unload_cleans_publisher(self):
        from types import SimpleNamespace
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from homeassistant.core import HomeAssistant
        import custom_components.water_treatment as component
        with TemporaryDirectory() as directory:
            hass = HomeAssistant(directory)
            class Manager:
                publisher = None
                envelope = {'notifications': {'lifecycle_seq': 0, 'transitions': [], 'observations': {}}}
                async def refresh_notifications(self): pass
            manager = Manager()
            async def setup_filters(hass): hass.data.setdefault('water_treatment', {})['filters'] = manager
            async def register_panel(hass): pass
            with patch.object(component, 'async_setup_filters', setup_filters), \
                 patch.object(component, 'async_register_panel', register_panel), \
                 patch.object(component, 'async_unregister_panel'):
                await component.async_setup_entry(hass, SimpleNamespace(entry_id='test-entry'))
                publisher = hass.data['water_treatment']['notification_publisher']
                self.assertTrue(publisher.runtime['verified'])
                self.assertEqual(publisher.runtime['fingerprint'], component.IMPORTED_FINGERPRINT)
                self.assertEqual(publisher.runtime['load_generation'], publisher.session)
                self.assertEqual(publisher.runtime['process_session'], hass.data['nikas_notifications_process_session'])
                await component.async_unload_entry(hass, SimpleNamespace(entry_id='test-entry'))
                self.assertTrue(publisher.stopped)
                self.assertNotIn('filters', hass.data['water_treatment'])
            await hass.async_stop(force=True)

    async def test_real_event_dispatch_reconnect_state_timer_and_unload(self):
        import asyncio
        from copy import deepcopy
        from datetime import timedelta
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace
        from unittest.mock import patch
        from homeassistant.core import HomeAssistant, HassJob, HassJobType, SupportsResponse
        from homeassistant.helpers.event import async_track_time_interval, async_track_time_change
        import custom_components.water_treatment as component

        with TemporaryDirectory() as directory:
            hass = HomeAssistant(directory)
            entry = SimpleNamespace(entry_id='test-entry')
            manager = SimpleNamespace(publisher=None, envelope={'notifications': {
                'lifecycle_seq': 1, 'transitions': [{'lifecycle_seq': 1,
                    'transition_id': 'stable', 'observation': {}}], 'observations': {}}})
            refreshes, registrations, packets, timer_jobs = [], [], [], []
            cursor = 0

            async def refresh():
                refreshes.append(asyncio.get_running_loop())
            manager.refresh_notifications = refresh

            async def setup_filters(hass):
                hass.data.setdefault('water_treatment', {})['filters'] = manager
            async def register_panel(hass):
                pass
            async def register(call):
                registrations.append(dict(call.data))
                return {'accepted': True, 'lifecycle_cursor': cursor}
            async def sync(call):
                nonlocal cursor
                packets.append(deepcopy(dict(call.data)))
                if call.data['transitions']:
                    cursor = call.data['transitions'][-1]['lifecycle_seq']
                return {'accepted': True, 'lifecycle_cursor': cursor}

            # Use HA's actual event helper and timer scheduler, accelerating only
            # the interval in this isolated test. Capture the midnight job type.
            def interval(hass, action, period):
                self.assertEqual(period, timedelta(minutes=1))
                timer_jobs.append(HassJob(action))
                return async_track_time_interval(hass, action, period)
            def midnight(hass, action, **kwargs):
                self.assertEqual(kwargs, {'hour': 0, 'minute': 0, 'second': 0})
                timer_jobs.append(HassJob(action))
                return async_track_time_change(hass, action, **kwargs)

            try:
                with patch.object(component, 'async_setup_filters', setup_filters), \
                     patch.object(component, 'async_register_panel', register_panel), \
                     patch.object(component, 'async_unregister_panel'), \
                     patch.object(component, 'async_track_time_interval', interval), \
                     patch.object(component, 'async_track_time_change', midnight):
                    await component.async_setup_entry(hass, entry)
                    publisher = manager.publisher
                    await hass.async_block_till_done()
                    self.assertIsNone(publisher.cursor)

                    # Centre starts after the producer. This goes through the
                    # actual EventBus job dispatcher, not a direct method call.
                    hass.services.async_register('nikas_notifications', 'register_source',
                        register, supports_response=SupportsResponse.ONLY)
                    hass.services.async_register('nikas_notifications', 'sync_source',
                        sync, supports_response=SupportsResponse.ONLY)
                    hass.bus.async_fire('nikas_notifications_ready')
                    await hass.async_block_till_done()
                    self.assertEqual(publisher.cursor, 1)
                    self.assertEqual(len(registrations), 1)
                    self.assertEqual([t['transition_id'] for p in packets
                                      for t in p['transitions']], ['stable'])

                    before = len(refreshes)
                    hass.bus.async_fire('nikas_notifications_reconcile', {'source': {'domain': 'other'}})
                    await hass.async_block_till_done()
                    self.assertEqual(len(registrations), 1)
                    self.assertEqual(len(refreshes), before)
                    hass.bus.async_fire('nikas_notifications_reconcile', {'source': publisher.source})
                    await hass.async_block_till_done()
                    self.assertEqual(len(registrations), 2)
                    self.assertEqual(publisher.cursor, 1)

                    before = len(refreshes)
                    hass.states.async_set(component.ENTITY_MAP['drinking_total'], '123.4')
                    await hass.async_block_till_done()
                    self.assertGreater(len(refreshes), before)
                    self.assertTrue(all(j.job_type is HassJobType.Callback for j in timer_jobs))
                    before = len(refreshes)
                    publisher.unsubscribers.append(async_track_time_interval(
                        hass, timer_jobs[0].target, timedelta(milliseconds=30)))
                    await asyncio.sleep(.15)
                    await hass.async_block_till_done()
                    self.assertGreater(len(refreshes), before)
                    self.assertTrue(all(loop is hass.loop for loop in refreshes))
                    self.assertEqual([t['transition_id'] for p in packets
                                      for t in p['transitions']], ['stable'])

                    await component.async_unload_entry(hass, entry)
                    self.assertTrue(publisher.stopped)
                    self.assertFalse(publisher.tasks)
                    before = len(refreshes)
                    hass.bus.async_fire('nikas_notifications_ready')
                    hass.states.async_set(component.ENTITY_MAP['drinking_total'], '123.5')
                    await asyncio.sleep(.075)
                    await hass.async_block_till_done()
                    self.assertEqual(len(refreshes), before)
            finally:
                if manager.publisher is not None and not manager.publisher.stopped:
                    await manager.publisher.stop()
                await hass.async_stop(force=True)
                hass.import_executor.shutdown(wait=True)
