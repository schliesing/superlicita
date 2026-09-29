from app.config import resolve_portal_transparencia_token
from app.services.cnpj_dossier import normalize_cnpj, valid_cnpj


def test_cnpj_normalization_and_check_digits() -> None:
    assert normalize_cnpj("00.394.502/0001-44") == "00394502000144"
    assert valid_cnpj("00.394.502/0001-44") is True


def test_cnpj_rejects_invalid_values() -> None:
    assert valid_cnpj("11.111.111/1111-11") is False
    assert valid_cnpj("123") is False


def test_transparencia_uses_cofre_key_when_token_empty() -> None:
    env = {
        "PORTAL_TRANSPARENCIA_TOKEN": "",
        "PORTAL_TRANSPARENCIA_KEY": "cofrekey32charsnotasecretxxxx",
    }
    assert resolve_portal_transparencia_token("", env) == "cofrekey32charsnotasecretxxxx"


def test_transparencia_token_wins_over_key() -> None:
    env = {
        "PORTAL_TRANSPARENCIA_TOKEN": "token-oficial",
        "PORTAL_TRANSPARENCIA_KEY": "chave-cofre",
    }
    assert resolve_portal_transparencia_token("token-oficial", env) == "token-oficial"


def test_transparencia_missing_when_both_blank() -> None:
    env = {"PORTAL_TRANSPARENCIA_TOKEN": "   ", "PORTAL_TRANSPARENCIA_KEY": ""}
    assert resolve_portal_transparencia_token(None, env) is None
