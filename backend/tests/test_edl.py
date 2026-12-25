from app.services.edl import generate_edl


def test_generate_edl_keeps_unedited_content():
    edl = generate_edl(10.0, [])
    assert edl['timeline'] == [{'start': 0.0, 'end': 10.0, 'operation': 'keep'}]


def test_generate_edl_removes_midsection():
    edl = generate_edl(10.0, [{'start': 3.0, 'end': 5.0}])
    assert edl['timeline'] == [
        {'start': 0.0, 'end': 3.0, 'operation': 'keep'},
        {'start': 5.0, 'end': 10.0, 'operation': 'keep'},
    ]
