"""Indexed per-memory quote series shared by overlapping trade windows."""

DEFAULT_MINUTES=15
OPEN_END=2**63-1

def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS quotes(ms INTEGER PRIMARY KEY,bid REAL NOT NULL,ask REAL NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS windows(sample TEXT PRIMARY KEY,first INTEGER NOT NULL,closed INTEGER,until_ms INTEGER NOT NULL)')
    db.execute('CREATE INDEX IF NOT EXISTS window_end ON windows(until_ms)')

def begin(db,key,ms):
    db.execute('INSERT OR IGNORE INTO windows VALUES(?,?,NULL,?)',(key,ms,OPEN_END))

def finish(db,key,ms,cfg,invalid=False):
    minutes=0 if invalid else cfg.get('postMinutes',DEFAULT_MINUTES)
    db.execute('UPDATE windows SET closed=?,until_ms=? WHERE sample=? AND closed IS NULL',
               (ms,ms+minutes*60000,key))

def append(db,points):
    if not points:return
    # A late history update may shorten a window. Reads always respect its final bounds.
    ranges=db.execute('SELECT first,until_ms FROM windows WHERE until_ms>=? AND first<=?',
                      (points[0][0],points[-1][0])).fetchall()
    if not ranges:return
    rows=[(ms,bid,ask) for ms,bid,ask in points if ask>=bid>0 and
          any(start<=ms<=end for start,end in ranges)]
    if not rows:return
    if len(rows)==1 and db.execute('SELECT 1 FROM quotes WHERE ms=?',(rows[0][0],)).fetchone():return
    db.executemany('INSERT OR IGNORE INTO quotes VALUES(?,?,?)',rows)

def read_path(db,key,after=False):
    row=db.execute('SELECT first,closed,until_ms FROM windows WHERE sample=?',(str(key),)).fetchone()
    if not row:return
    start,closed,end=row
    if after:
        if closed is None:return
        start=max(start,closed+1)
    yield from db.execute('SELECT ms,bid,ask FROM quotes WHERE ms BETWEEN ? AND ? ORDER BY ms',(start,end))

def tracking(db,ms):
    if not ms:return 0
    return db.execute('SELECT COUNT(*) FROM windows WHERE until_ms>=? AND closed<?',(ms,ms)).fetchone()[0]
