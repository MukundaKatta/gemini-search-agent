from gemini_search_agent.mcp_stub import (
    _INDICES,
    _LOGS,
    _PRODUCTS,
    list_indices_response,
    get_mappings_response,
    search_response,
    count_errors_response,
)


def test_data_seeded():
    assert len(_LOGS) == 482
    assert len(_PRODUCTS) == 5
    assert "service-logs-2026.05" in _INDICES
    assert "products" in _INDICES


def test_list_indices_returns_two():
    payload = list_indices_response()
    names = [i["name"] for i in payload["indices"]]
    assert "service-logs-2026.05" in names
    assert "products" in names


def test_get_mappings_has_field_types():
    payload = get_mappings_response("service-logs-2026.05")
    assert payload["mappings"]["log.level"] == "keyword"
    assert payload["mappings"]["http.duration_ms"] == "float"


def test_search_match_all_returns_all_docs_with_size_cap():
    payload = search_response("service-logs-2026.05", {"match_all": {}}, size=5)
    assert payload["total"] == 482
    assert len(payload["hits"]) == 5


def test_search_term_filter_returns_filtered_subset():
    payload = search_response(
        "service-logs-2026.05",
        {"term": {"log.level": "ERROR"}},
        size=100,
    )
    assert payload["total"] > 0
    assert all(h["_source"]["log.level"] == "ERROR" for h in payload["hits"])


def test_search_bool_must_combines_clauses():
    payload = search_response(
        "service-logs-2026.05",
        {"bool": {"must": [
            {"term": {"log.level": "ERROR"}},
            {"term": {"service.name": "checkout-api"}},
        ]}},
        size=100,
    )
    assert all(
        h["_source"]["log.level"] == "ERROR" and h["_source"]["service.name"] == "checkout-api"
        for h in payload["hits"]
    )


def test_count_errors_totals_match_search():
    payload = count_errors_response()
    by_search = search_response("service-logs-2026.05",
                                {"term": {"log.level": "ERROR"}},
                                size=1)
    assert payload["total_errors"] == by_search["total"]
    assert sum(payload["by_service"].values()) == payload["total_errors"]


def test_count_errors_filtered_by_service():
    payload = count_errors_response(service="checkout-api")
    assert payload["service_filter"] == "checkout-api"
    assert payload["total_errors"] <= count_errors_response()["total_errors"]


def test_search_products_by_in_stock():
    payload = search_response("products", {"term": {"in_stock": True}}, size=20)
    assert all(h["_source"]["in_stock"] is True for h in payload["hits"])
