"""Validate the actual maintenance instant, in the HA local time zone."""
from datetime import date, datetime, time, timezone
import re


def maintenance_instant(payload, stamp, now, default_now=False):
    day = date.fromisoformat(stamp)
    value = payload.get('time')
    current = payload.get('performed_now', False)
    if not isinstance(current, bool):
        raise ValueError('Неверный признак текущего времени')
    if value not in (None, ''):
        if current:
            raise ValueError('Выберите текущее или указанное время')
        if not isinstance(value, str) or not re.fullmatch(r'[0-9]{2}:[0-9]{2}', value):
            raise ValueError('Укажите время в формате ЧЧ:ММ')
        wall = datetime.combine(day, time.fromisoformat(value))
        candidates = set()
        for fold in (0, 1):
            candidate = wall.replace(tzinfo=now.tzinfo, fold=fold)
            utc = candidate.astimezone(timezone.utc)
            if utc.astimezone(now.tzinfo).replace(tzinfo=None) == wall:
                candidates.add(utc)
        if len(candidates) != 1:
            raise ValueError('Это местное время неоднозначно или не существует')
        instant = candidates.pop()
        if instant > now.astimezone(timezone.utc):
            raise ValueError('Время не может быть в будущем')
        return instant.astimezone(now.tzinfo).isoformat()
    # Legacy clients may pass performed_now for past dates; never infer a time.
    if day == now.date() and (current or default_now):
        return now.isoformat()
    return None
