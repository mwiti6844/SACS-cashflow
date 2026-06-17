"""End-to-end: login -> create client -> generate report -> PDF exists & downloads."""
from tests.conftest import login


def _create_client(client) -> int:
    resp = client.post(
        "/clients",
        data={
            "household_name": "Smith Household",
            "client1_name": "Pat Smith",
            "client1_salary": "8000",
            "client2_name": "Jamie Smith",
            "client2_salary": "7000",
            "expense_budget": "11000",
            "insurance_deductible_total": "2500",
        },
        follow_redirects=False,
    )
    assert resp.status_code == 303
    return int(resp.headers["location"].rsplit("/", 1)[1])


def test_full_report_flow_generates_downloadable_pdf(client):
    login(client)
    client_id = _create_client(client)

    # Detail page shows the computed excess and target.
    detail = client.get(f"/clients/{client_id}")
    assert detail.status_code == 200
    assert "$4,000/mo" in detail.text  # excess = 15,000 - 11,000
    assert "$68,500" in detail.text    # target = 6*11,000 + 2,500

    # Generate (create draft + finalize in one submit).
    resp = client.post(
        f"/clients/{client_id}/reports",
        data={"private_reserve_balance": "75000", "investment_balance": "15000"},
        follow_redirects=False,
    )
    assert resp.status_code == 303

    # History now shows a finalized report with a download link.
    detail = client.get(f"/clients/{client_id}")
    assert "finalized" in detail.text
    assert "Download PDF" in detail.text

    # The PDF downloads and is a real PDF.
    pdf = client.get("/reports/1/pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"


def test_missing_balance_is_rejected(client):
    login(client)
    client_id = _create_client(client)
    resp = client.post(
        f"/clients/{client_id}/reports",
        data={"private_reserve_balance": "75000", "investment_balance": ""},
        follow_redirects=False,
    )
    assert resp.status_code == 400


def test_use_last_value_prefill_appears_after_first_report(client):
    login(client)
    client_id = _create_client(client)
    # No history yet -> no suggestion.
    form = client.get(f"/clients/{client_id}/reports/new")
    assert "Use last value" not in form.text

    client.post(
        f"/clients/{client_id}/reports",
        data={"private_reserve_balance": "75000", "investment_balance": "15000"},
        follow_redirects=False,
    )
    # Now the prior balances are suggested.
    form = client.get(f"/clients/{client_id}/reports/new")
    assert "Use last value" in form.text
    assert "75000.00" in form.text


def test_finalized_report_is_not_regenerated(client):
    login(client)
    client_id = _create_client(client)
    client.post(
        f"/clients/{client_id}/reports",
        data={"private_reserve_balance": "75000", "investment_balance": "15000"},
        follow_redirects=False,
    )
    first_pdf = client.get("/reports/1/pdf")
    assert first_pdf.status_code == 200
    first_bytes = first_pdf.content

    # Re-posting finalize must be a no-op (status already finalized).
    resp = client.post("/reports/1/finalize", follow_redirects=False)
    assert resp.status_code == 303

    # The stored PDF is unchanged — it's the permanent record.
    second_pdf = client.get("/reports/1/pdf")
    assert second_pdf.content == first_bytes
