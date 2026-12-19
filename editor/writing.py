"""Named co-writing rooms. Only the authenticated relay writes these private drafts."""
import hashlib
import re

import accounts
import auth
import contributions
import features
import proposals


def room_id(label, space, title):
    # This namespace is disjoint from the editor's Markdown file ids.
    scope = "\0".join((label, space["slug"], space["doc"], title))
    return label + "/.writing/" + hashlib.sha256(scope.encode()).hexdigest()


def is_room(fid):
    return isinstance(fid, str) and "/.writing/" in fid


def invite(db, label, space, title, request):
    if (not title or len(title) > 100 or proposals.forbidden(title)
            or re.search(r"[<>/\\\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]", title)):
        raise PermissionError
    room = room_id(label, space, title)
    db.execute("INSERT OR IGNORE INTO writing_rooms(room,project,title) VALUES(?,?,?)",
               (room, label, title))
    db.execute("INSERT INTO writing_grants VALUES(?,?)", (request, room))


def available(store, user):
    if not (accounts.DB and features.enabled(store.cfg, "co_writers")
            and isinstance(user, auth.PersonSession) and contributions.member(user)):
        return []
    person = features.identity(user)
    rooms = []
    with accounts.connect() as db:
        for label, space in contributions.spaces(store, released=False):
            role = person.role(label)
            if role not in ("author", "co_writer") or not store.can_open(user, label):
                continue
            for room, title in db.execute("""
                    SELECT room,title FROM writing_rooms r WHERE project=? AND
                    (? OR EXISTS(SELECT 1 FROM writing_grants g JOIN paper_invitations i USING(request)
                        WHERE g.room=r.room AND i.uid=? AND i.project=r.project
                        AND i.role='co_writer' AND i.revoked IS NULL)) ORDER BY title""",
                    (label, role == "author", user["id"])):
                if room == room_id(label, space, title):
                    rooms.append(dict(id=room, paper=label, title=title, role=role))
    return rooms


def draft(store, fid, error, *, text=None, base=None):
    """Single relay per editor. Fail closed on a stale base or changed paper mapping."""
    label = fid.partition("/")[0]
    space = dict(contributions.spaces(store, released=False)).get(label)
    if not (space and accounts.DB and features.enabled(store.cfg, "co_writers")):
        raise error(403, "Unavailable draft")
    with accounts.connect(write=text is not None) as db:
        row = db.execute("SELECT title,body,revision FROM writing_rooms WHERE room=? AND project=?",
                         (fid, label)).fetchone()
        if not row or room_id(label, space, row[0]) != fid:
            raise error(403, "Unavailable draft")
        _, current, version = row
        if text is not None and text != current:
            if str(version) != base:
                raise error(409, "Draft changed")
            version += 1
            db.execute("UPDATE writing_rooms SET body=?, revision=? WHERE room=?", (text, version, fid))
            current = text
        return dict(text=current, version=str(version))
