import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "codeswitch"))
from scoring import entity_match, normalise, wer  # noqa: E402


def test_codes_and_accounts_become_one_token():
    assert normalise("ERR pay 502 aa raha hai, account ACR 10156.") == \
        ["err_pay_502", "aa", "raha", "hai", "account", "acr10156"]
    assert normalise("ERR_PAY_502") == normalise("err-pay-502") == ["err_pay_502"]
    assert normalise("ERR_PAY_UPI_408") == ["err_pay_upi_408"]      # longest code wins


def test_transliteration_variants_are_folded():
    assert normalise("Main bol raha hu, nahin ho raha") == normalise("main bol raha hoon nahi ho raha")


def test_wer():
    assert wer(["a", "b", "c", "d"], ["a", "x", "c"]) == (0.5, 2)   # 1 substitution + 1 deletion
    assert wer(["a"], ["a"]) == (0.0, 0)


def test_entity_match_ignores_case_and_order():
    assert entity_match(["ERR_PAY_502", "RATE_429"], ["rate_429", "ERR_PAY_502"])
    assert not entity_match(["ERR_PAY_502"], [])


def test_expected_texts_normalise_to_their_entities():
    items = json.loads((Path(__file__).resolve().parents[1] / "codeswitch" / "utterances.json").read_text("utf-8"))
    assert len(items) == 15
    for it in items:
        words = normalise(it["expected"])
        for c in it["errorCodes"]:
            assert c.lower() in words, it["id"]
        for a in it["accountIds"]:
            assert a.lower().replace("-", "") in words, it["id"]


def test_spoken_code_forms_become_the_code_token():
    assert normalise("DB time out 5003 aata hai") == ["db_timeout_5003", "aata", "hai"]
    assert normalise("got deploy error health check") == ["got", "deploy_err_healthcheck"]
    assert normalise("certificate expired 495") == ["cert_expired_495"]
    assert normalise("Pay 504 aa raha hai")[0] == "err_pay_504"          # customers drop the ERR
    assert normalise("Nova Pay ka roll back") == ["novapay", "ka", "rollback"]
