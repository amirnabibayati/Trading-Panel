"""Normalize broker wall-clock seconds only for journal presentation and exports."""
import json
import time
from datetime import datetime, timezone
from archive import enrich


def log_anchor(link):
    # MT5 writes TimeCurrent() and flushes each event to this local file.
    if not link:
        return None
    try:
        path = link.folder / 'events'
        stat = path.stat()
        with path.open('rb') as f:
            f.seek(max(0, stat.st_size - 2048))
            line = f.read().splitlines()[-1].decode('ascii').split('|')
        if len(line) != 29 or path.stat().st_mtime_ns != stat.st_mtime_ns:
            return None
        dt = datetime.strptime(line[1], '%Y.%m.%d %H:%M:%S')
        return dt.replace(tzinfo=timezone.utc).timestamp(), stat.st_mtime
    except (OSError, ValueError, IndexError):
        return None


class JournalClock:
    def __init__(self):
        self.clear()

    def clear(self):
        self.folder = None
        self.anchors = {}
        self.last = None
        self.closed = {}

    def observe(self, broker, utc):
        # Reject stale quotes instead of treating a weekend gap as a clock shift.
        offset = round((broker - utc) / 900) * 900
        if abs(offset) > 14 * 3600 or abs(broker - utc - offset) > 15:
            return
        day = int(broker // 86400)
        if self.anchors.get(day) == offset:
            return
        self.anchors[day] = offset
        self.closed.clear()
        try:
            path = self.folder / 'journal-clock.json'
            tmp = path.with_suffix('.tmp')
            tmp.write_text(json.dumps(self.anchors), 'ascii')
            tmp.replace(path)
        except OSError:
            pass  # Keep the measured offset in memory for read-only accounts.

    def utc(self, stamp):
        if not stamp or not self.anchors:
            return stamp
        day = int(stamp // 86400)
        if day not in self.anchors:
            day = min(self.anchors, key=lambda d: abs(d-day))
        return stamp - self.anchors[day]

    def project(self, group):
        g = dict(group)
        g['members'] = [dict(p, time=self.utc(p['time']), end=self.utc(p.get('end')))
                        for p in group['members']]
        g['time'] = min(p['time'] for p in g['members'])
        g['end'] = self.utc(group.get('end'))
        for field in ('startMs', 'endMs', 'timeMs'):
            if g.get(field):
                ms = g[field]
                g[field] = self.utc(ms // 1000) * 1000 + ms % 1000
        # Python UI events already use Unix time. MT5 events use broker time.
        g['events'] = [dict(ev, at=self.utc(ev['at'])) if
                       group.get('native') or ev['kind'] in ('SL', 'TP', 'External close')
                       else ev for ev in group.get('events', [])]
        return enrich(g, g['symbol'])

    def display(self, engine, state):
        if self.folder != engine.storage:
            self.clear()
            self.folder = engine.storage
            try:
                raw = json.loads((self.folder / 'journal-clock.json').read_text('ascii'))
                if isinstance(raw, dict):
                    self.anchors = {int(k):v for k,v in raw.items()
                                    if type(v) is int and abs(v)<=50400 and v%900==0}
            except (OSError, ValueError):
                pass
            anchor = log_anchor(engine.link)
            if anchor:
                self.observe(*anchor)
        tick = state['tickMs']
        if self.last is not None and tick > self.last:
            self.observe(tick/1000, time.time())
        self.last = tick
        # journal_state reuses the member list only for unchanged closed groups.
        groups, closed = [], {}
        for group in state['groups']:
            key = group['id']
            cached = self.closed.get(key)
            if group.get('end') and cached and cached[0] is group['members']:
                view = cached[1]
            else:
                view = self.project(group)
            if group.get('end'):
                closed[key] = (group['members'], view)
            groups.append(dict(view))
        self.closed = closed
        rows = [dict(p, time=self.utc(p['time']), end=self.utc(p.get('end')))
                for p in state['rows']]
        return dict(state, groups=groups, rows=rows)
