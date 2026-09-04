from app.services.cnpj_dossier import normalize_cnpj, valid_cnpj


def test_cnpj_normalization_and_check_digits() -> None:
    assert normalize_cnpj("00.394.502/0001-44") == "00394502000144"
    assert valid_cnpj("00.394.502/0001-44") is True


def test_cnpj_rejects_invalid_values() -> None:
    assert valid_cnpj("11.111.111/1111-11") is False
    assert valid_cnpj("123") is False
