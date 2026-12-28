def user_encodes_since(user_id, since_ts):
    c = _get()
    return c.execute(
        "SELECT COUNT(*) FROM encodes WHERE user_id=? AND ts>=?",
        (user_id, since_ts),
    ).fetchone()[0]


def encodes_since(since_ts):
    c = _get()
    return c.execute(
        "SELECT COUNT(*) FROM encodes WHERE ts>=?",
        (since_ts,),
    ).fetchone()[0]