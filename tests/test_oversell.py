"""Selling more shares than the account holds: 'add' (default) puts the proceeds on the balance, 'skip' leaves the
balance as it was (a negative position). FAKE data only."""


def _acct(c, aid):
    return next(a for a in c.get("/api/accounts").json()["accounts"] if a["id"] == aid)


def _sell(c, aid, shares, price, **kw):
    r = c.post("/api/transactions", json={"kind": "sell", "account_id": aid, "ticker": "TEST", "shares": shares,
                                          "price": price, "date": "2026-01-10 10:00", **kw})
    assert r.status_code == 200, r.text
    return r.json()


def test_sell_more_than_held_adds_to_balance_by_default(client):
    aid = client.post("/api/accounts", json={"name": "Test Brokerage", "type": "brokerage", "currency": "USD", "opening_balance": 1000}).json()["id"]
    client.post("/api/transactions", json={"kind": "buy", "account_id": aid, "ticker": "TEST", "shares": 10, "price": 50,
                                           "date": "2026-01-05 10:00"})
    assert _acct(client, aid)["balance"] == 1000  # 500 cash + 10 × 50
    t = _sell(client, aid, 30, 50)  # holds 10: 20 more than held
    assert t["oversell"] == "add"
    a = _acct(client, aid)
    assert a["cash_balance"] == 2000 and a["holdings_value"] == 0 and a["balance"] == 2000

    # the same sale with skip: the 20 not held stay a negative position, so the balance doesn't change by their proceeds
    client.put(f"/api/transactions/{t['id']}", json={"oversell": "skip"})
    a = _acct(client, aid)
    assert a["cash_balance"] == 2000 and a["holdings_value"] == -1000 and a["balance"] == 1000


def test_sell_without_any_holding_and_other_kinds(client):
    aid = client.post("/api/accounts", json={"name": "Test Checking", "type": "checking", "currency": "USD", "opening_balance": 0}).json()["id"]
    _sell(client, aid, 3, 100)
    a = _acct(client, aid)
    assert a["balance"] == 300 and a["holdings_value"] == 0
    e = client.post("/api/transactions", json={"kind": "expense", "account_id": aid, "amount": 5, "oversell": "skip"}).json()
    assert e["oversell"] is None  # only a sell has the option
