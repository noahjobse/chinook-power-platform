"""queries.py: results checked against the same seeded events computed in plain Python."""
from queries import count_provisional, price_spikes
from seed import make_event, seed

N = 60


def test_price_spikes_filters_and_orders(db, collection):
    seed(db, collection, n=N)
    prices = sorted((make_event(i)["pool_price_cad_mwh"] for i in range(N)), reverse=True)
    threshold = prices[len(prices) // 4]  # roughly the top quarter
    got = [e["pool_price_cad_mwh"] for e in price_spikes(db, collection, threshold)]
    assert got == [p for p in prices if p >= threshold]


def test_count_provisional_matches_seeded_data(db, collection):
    seed(db, collection, n=N)
    expected = sum(1 for i in range(N) if make_event(i)["meta"]["provisional"] is True)
    assert count_provisional(db, collection) == expected
