#!/usr/bin/env python3
"""Run beside ls-schedule-sync/refresh.py on REG.RU with the existing Fitness365 connection."""

import argparse
import fcntl
import json
import sys
from datetime import datetime, time, timedelta

import refresh as group_schedule


DESTINATION = group_schedule.SITE / 'directions/fitboxing/schedule.json'
TRAINER_NAME = 'Фера Кайбуллаева'
CLUB_SLUG = 'heroes'  # Fitness365 branchId 9. The client feed identifies it by venue.
TRAINER_ID = 'bfb1ee62-cad7-4c27-a827-732cc2d903ff'  # Fitness365 staffId 10208.
FITBOXING_ID = 'bd13b465-84e0-4ac9-8600-e780cb3f4854'  # Group serviceId 2070.
TITLE = 'Фитбоксинг'
DURATION = timedelta(hours=1)


def select_events(rows, now, until):
    # A blank feed for all clubs cannot confirm that there are no Fitboxing classes.
    if not any(group_schedule.normalize(row.get('location')) in group_schedule.CLUBS for row in rows):
        raise group_schedule.ScheduleError('В выгрузке Fitness365 нет записей знакомых клубов')

    candidates = []
    for row in rows:
        if group_schedule.normalize(row.get('subject')) != group_schedule.normalize(TITLE):
            continue
        service = row.get('service')
        trainer = row.get('personal')
        if (isinstance(service, dict) and service.get('id') == FITBOXING_ID
                and isinstance(trainer, dict) and trainer.get('id') == TRAINER_ID):
            candidates.append(row)

    ends = {row.get('internalTrainingId'): row.get('endDate') for row in candidates}
    slots = {}
    for start, event_id, (club, place), _, _, _, _, duration in group_schedule.public_events(candidates, now, until):
        if club != CLUB_SLUG or duration != 60:
            continue
        end = group_schedule.api_date(ends[event_id])
        if end - start == DURATION:
            slots[start] = {
                'start': start.isoformat(),
                'end': end.isoformat(),
                'name': TITLE,
                'trainer': TRAINER_NAME,
                'place': place,
            }
    return list(slots.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trigger', choices=('manual', 'cron'), default='manual')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    moscow = group_schedule.MOSCOW
    try:
        with (group_schedule.WORK / 'fitboxing-refresh.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            now = datetime.now(moscow)
            first = datetime.combine(now.date(), time.min, tzinfo=moscow)
            # Cover the next day's rolling window between midnight and the morning run.
            until = first + timedelta(days=15)
            rows = group_schedule.fetch_rows(first, until)
            checked = datetime.now(moscow)
            events = select_events(rows, checked, until)
            stamp = checked.isoformat(timespec='seconds')
            if not args.dry_run:
                snapshot = {'updatedAt': stamp, 'events': events}
                data = (json.dumps(snapshot, ensure_ascii=False) + '\n').encode('utf-8')
                group_schedule.atomic_write(DESTINATION, data, 0o644)
        action = 'validated' if args.dry_run else 'updated'
        print(f'{stamp} {args.trigger} {action} events={len(events)}')
    except (group_schedule.ScheduleError, OSError, ValueError) as error:
        stamp = datetime.now(moscow).isoformat(timespec='seconds')
        print(f'{stamp} {args.trigger} error: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
